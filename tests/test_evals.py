"""Keep the efficiency cases runnable and tied to the written dispatch rule."""

import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("router_evals", ROOT / "evals/run.py")
evals = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evals)


class EvalTests(unittest.TestCase):
    def setUp(self):
        self.suite = json.loads((ROOT / "evals/cases.json").read_text())

    def test_offline_cases_pass_and_live_cases_are_not_claimed(self):
        rows = evals.evaluate(self.suite, evals.bundle.load_config())
        self.assertEqual(len({row["id"] for row in rows}), len(self.suite["cases"]))
        self.assertEqual([row["id"] for row in rows if row["status"] == "FAIL"], [])
        self.assertEqual({row["status"] for row in rows if row["family"] == "live-quality"}, {"not run"})

    def test_families_do_not_cross_the_holdout_split(self):
        splits = {}
        for case in self.suite["cases"]:
            splits.setdefault(case["family"], set()).add(case["split"])
        self.assertTrue(all(len(value) == 1 for value in splits.values()), splits)
        self.assertEqual({next(iter(value)) for value in splits.values()}, {"dev", "holdout"})

    def test_replayed_thresholds_match_shared_dispatch(self):
        text = (ROOT / "skills/agent-orch-router/references/dispatch.md").read_text()
        context, calls = re.search(r"~(\d+)K context tokens, after ~(\d+) consecutive direct tool calls", text).groups()
        self.assertEqual(int(context) * 1000, self.suite["handoff"]["context_threshold"])
        self.assertEqual(int(calls), self.suite["handoff"]["direct_calls"])

    def test_lean_expectation_fails_when_the_setting_is_removed(self):
        config = evals.bundle.load_config()
        config["claude"]["modes"]["implementation"]["lean_jobs"] = []
        failed = {row["family"] for row in evals.evaluate(self.suite, config) if row["status"] == "FAIL"}
        self.assertEqual(failed, {"review-launch"})


if __name__ == "__main__":
    unittest.main()
