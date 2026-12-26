"""Keep the efficiency cases runnable and tied to the written dispatch rule."""

import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("router_evals", ROOT / "evals/run.py")
evals = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evals)


class EvalTests(unittest.TestCase):
    def setUp(self):
        self.suite = json.loads((ROOT / "evals/cases.json").read_text())

    def test_offline_cases_pass_and_live_cases_record_a_result(self):
        rows = evals.evaluate(self.suite, evals.bundle.load_config())
        self.assertEqual(len({row["id"] for row in rows}), len(self.suite["cases"]))
        self.assertEqual([row["id"] for row in rows if row["status"] == "FAIL"], [])
        for case in self.suite["cases"]:
            if case["kind"] == "live":
                self.assertIn(case["status"], {"kept", "rejected", "optional"})
                self.assertRegex(case["result"], r"\d")

    def test_families_do_not_cross_the_holdout_split(self):
        splits = {}
        for case in self.suite["cases"]:
            splits.setdefault(case["family"], set()).add(case["split"])
        self.assertTrue(all(len(value) == 1 for value in splits.values()), splits)
        self.assertEqual({next(iter(value)) for value in splits.values()}, {"dev", "holdout"})

    def test_shared_dispatch_asks_for_one_long_wait(self):
        text = (ROOT / "skills/agent-orch-router/references/dispatch.md").read_text()
        self.assertIn("Prefer completion events, then one long wait", text)

    @staticmethod
    def replay():
        spec = importlib.util.spec_from_file_location("router_replay", ROOT / "evals/replay.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_replay_tells_waiting_from_work(self):
        kind = self.replay().kind
        for name, arguments in [("wait_agent", "{}"), ("write_stdin", json.dumps({"session_id": 1, "chars": ""})),
                                ("write_stdin", json.dumps({"session_id": 1})), ("exec_command", json.dumps({"cmd": "sleep 30"})),
                                ("exec_command", json.dumps({"cmd": "while true; do sleep 5; done"})),
                                ("exec_command", json.dumps({"cmd": "make\nsleep 30"})), ("exec", "make\nsleep 30"),
                                ("exec_command", json.dumps({"cmd": "bash -lc 'sleep 30'"})),
                                ("exec_command", json.dumps({"cmd": 'bash -lc "sleep 30"'})),
                                ("exec", "tools.exec_command({cmd:'sleep 30'})"), ("exec", "tools.exec_command({cmd: `sleep 30`})")]:
            self.assertEqual(kind(name, arguments), "wait", (name, arguments))
        for name, arguments in [("write_stdin", json.dumps({"chars": "yes\n"})), ("exec_command", json.dumps({"cmd": "rg 'sleep 30' src"})),
                                ("exec_command", json.dumps({"cmd": 'rg "sleep 30" src'})),
                                ("exec_command", json.dumps({"cmd": 'rg "wait|sleep 30" src'})), ("exec_command", json.dumps({"cmd": "sleep 1"}))]:
            self.assertEqual(kind(name, arguments), "direct", (name, arguments))

    def test_lean_expectation_fails_when_the_setting_is_removed(self):
        config = evals.bundle.load_config()
        config["claude"]["modes"]["implementation"]["lean_jobs"] = []
        failed = {row["family"] for row in evals.evaluate(self.suite, config) if row["status"] == "FAIL"}
        self.assertEqual(failed, {"review-launch"})

    def test_suite_covers_each_problem_type_within_the_agreed_size(self):
        self.assertTrue(20 <= len(self.suite["cases"]) <= 30)
        self.assertLessEqual({"review-launch", "waiting", "repeat-read", "retry", "slow-tool", "intervention", "lookalike"},
                             {case["family"] for case in self.suite["cases"]})

    def test_lookalikes_fail_when_their_rule_is_removed(self):
        source = (ROOT / "evals/replay.py").read_text()
        rules = {"lookalike-01": ("if Path(name).name not in changed", ""), "lookalike-02": ("            seen = {}\n", ""),
                 "lookalike-03": ("request < turn[\"requests\"] and ", ""), "lookalike-04": ("            if typed(payload):", "            if True:")}
        cases = {case["id"]: case for case in self.suite["cases"]}
        for name, (rule, replacement) in rules.items():
            self.assertEqual(source.count(rule), 1, rule)
            changed = {"__name__": "changed"}
            exec(source.replace(rule, replacement), changed)
            original, evals.replay.measure = evals.replay.measure, changed["measure"]
            try:
                self.assertFalse(evals.trace(cases[name], self.suite, None)[0], name)
            finally:
                evals.replay.measure = original
            self.assertTrue(evals.trace(cases[name], self.suite, None)[0], name)

    def test_retry_counts_each_failure_once(self):
        case = {"requests": 5, "context_k": 10, "steps": [[0, "fail", "make docs"], [1, "pass", "make docs -B"], [2, "pass", "make docs -k"]],
                "expect": {"failed_commands": 1, "retries": 1}}
        self.assertTrue(evals.trace(case, self.suite, None)[0])

    def test_interrupt_counts_as_an_intervention(self):
        case = {"requests": 3, "context_k": 10, "steps": [[2, "interrupt"]], "expect": {"interrupts": 1, "turns_with_intervention": 1}}
        self.assertTrue(evals.trace(case, self.suite, None)[0])

    def test_dispatch_already_limits_retries(self):
        self.assertIn("Retry only with changed inputs", (ROOT / "skills/agent-orch-router/references/dispatch.md").read_text())

    def test_replay_counts_only_governed_controller_turns_in_scope(self):
        replay = self.replay()
        def line(kind, stamp="2026-12-02T00:00:00Z", **payload):
            return json.dumps({"timestamp": stamp, "type": kind, "payload": payload})
        def session(cwd, source="vscode", prompt="$agent-orch-router go", stamp="2026-12-02T00:00:00Z"):
            out = [line("session_meta", stamp, cwd=cwd, source=source), line("event_msg", stamp, type="task_started"),
                   line("response_item", stamp, type="message", role="user", content=prompt)]
            for index in range(14):
                name = "wait_agent" if index == 13 else "exec"
                out.append(line("response_item", stamp, type="function_call", name=name, arguments="{}"))
                out.append(line("event_msg", stamp, type="token_count", info={
                    "total_token_usage": {"total_tokens": (index + 1) * 150_000},
                    "last_token_usage": {"input_tokens": 149_000, "output_tokens": 1_000}}))
            return "\n".join(out) + "\n"
        with tempfile.TemporaryDirectory() as folder:
            def result(text):
                path = Path(folder) / "rollout.jsonl"
                path.write_text(text)
                return replay.measure((path, "2026-12-01", "2026-12-31", {"/project"}))
            counted = result(session("/project"))
            self.assertEqual((counted["turns"], counted["requests"], counted["tokens"]), (1, 14, 2_100_000))
            self.assertEqual((counted["wait_tokens"], counted["late_direct_tokens"]), (150_000, 150_000))
            # Parallel calls in one request count one by one.
            grouped = [json.loads(row) for row in session("/project").splitlines()]
            first = next(index for index, row in enumerate(grouped) if row["payload"].get("name") == "exec")
            grouped[first:first] = [grouped[first]] * 12
            self.assertEqual(result("\n".join(map(json.dumps, grouped)) + "\n")["late_direct_tokens"], 13 * 150_000)
            for text in (session("/other"), session("/project", source={"subagent": {}}), "",
                         session("/project", prompt="unrelated"), session("/project", stamp="2026-11-02T00:00:00Z")):
                self.assertEqual(result(text)["tokens"], 0)


if __name__ == "__main__":
    unittest.main()
