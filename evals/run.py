#!/usr/bin/env python3
"""Offline router efficiency cases. Launches nothing.

Launch cases run the real planner and check flags, then replay measured request counts without the dropped
listings. Wait cases replay measured context sizes with one wait. Trace cases rebuild a session from the rounded
counts of a real turn, or from a lookalike that is no fault, and check what evals/replay.py reports. Token results are counterfactual estimates
that assume the same work. They do not measure answer quality; recorded live results do.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("router_bundle", ROOT / "scripts/bundle.py")
bundle = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bundle)
REPLAY = importlib.util.spec_from_file_location("router_replay", ROOT / "evals/replay.py")
replay = importlib.util.module_from_spec(REPLAY)
REPLAY.loader.exec_module(replay)
LEAN_FLAGS = ("--disable-slash-commands", "--strict-mcp-config", "--no-chrome")


def launch(case, suite, config):
    with tempfile.TemporaryDirectory() as folder:
        prompt = Path(folder) / "prompt.txt"
        prompt.write_text("Review.")
        resolved = bundle.resolve(config, mode=case["mode"], job=case["job"], code=case["profile"])
        plan = bundle.launch_plan(resolved, folder, prompt, folder)
    args, choice = plan["argv"], resolved["choices"][0]
    lean = all(flag in args for flag in LEAN_FLAGS)
    ok = (lean == case["expect_lean"] and any(flag in args for flag in LEAN_FLAGS) == lean
          and args[args.index("--model") + 1] == choice["model"] and args[args.index("--effort") + 1] == choice["effort"]
          and args[args.index("--tools") + 1] == "default" and "--dangerously-skip-permissions" in args)
    before = case.get("total_tokens", 0)
    dropped = sum(suite["prefix_tokens"][key] for key in ("skill_listing", "mcp_instructions", "deferred_tool_names"))
    return ok, before, before - (dropped * case["requests"] if lean and before else 0)


def wait(case, _suite, _config):
    context = case["context_k"] * 1000
    return True, case["waits"] * context, context


def session(case):
    """A synthetic Codex session. A step's first number is how many requests came before it."""
    day, rows, started = "2026-12-01T00:00:00Z", [], 1_800_000_000_000

    def add(kind, **payload):
        rows.append({"timestamp": day, "type": kind, "payload": payload})

    def say(label, content):
        add("response_item", type="message", role="user", content=[{"type": "input_text", "text": content}],
            internal_chat_message_metadata_passthrough={"content_item_kinds": [label]})

    def run(shell, failed=False, output="", start=0, seconds=1):
        add("event_msg", type="item_completed", started_at_ms=started + start * 1000, item={
            "type": "CommandExecution", "command": ["zsh", "-lc", shell], "exit_code": int(failed),
            "aggregated_output": output, "duration": {"secs": seconds, "nanos": 0}})

    def step(kind, *args):
        if kind == "read":
            name, chars = args
            run(f"cat docs/{name}", output="\n".join(f"{name} line {row} ".ljust(100, ".") for row in range(chars // 100)))
        elif kind in ("fail", "pass"):
            run(args[0], failed=kind == "fail")
        elif kind == "slow":
            run(f"job {len(rows)}", start=args[0], seconds=args[1])
        elif kind == "edit":
            add("event_msg", type="item_completed", item={"type": "FileChange", "changes": {f"/work/docs/{args[0]}": {}}})
        elif kind == "compact":
            add("compacted")
        elif kind == "interrupt":
            add("event_msg", type="turn_aborted", reason="interrupted")
        else:
            say(*{"typed": ("user.text", "Also cover the other case."),
                  "reply": ("user.text", "<send_user_message_question_reply>Yes</send_user_message_question_reply>"),
                  "heartbeat": ("user.heartbeat", "<heartbeat>"),
                  "injected": ("environments.environment_context", "<environment_context>")}[kind])

    add("session_meta", cwd="/work", source="vscode")
    add("event_msg", type="task_started")
    say("skills.selected_skill_instructions", "$agent-orch-router")
    context = case["context_k"] * 1000
    for done in range(case["requests"] + 1):
        for at, *parts in case["steps"]:
            if at == done:
                step(*parts)
        if done < case["requests"]:
            add("event_msg", type="token_count", info={"total_token_usage": {"total_tokens": (done + 1) * context},
                                                       "last_token_usage": {"input_tokens": context, "output_tokens": 0}})
    return rows


def trace(case, _suite, _config):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rollout.jsonl"
        path.write_text("\n".join(map(json.dumps, session(case))) + "\n")
        found = replay.measure((path, "2026-12-01", "2026-12-01", {"/work"}))
    ok = found["turns"] == 1 and all(found[key] == value for key, value in case["expect"].items())
    # The most that removing every repeat could save. A first attempt that fails is not always avoidable.
    return ok, found["tokens"], found["tokens"] - found["retry_tokens"] - found["reread_carried_tokens"]


KINDS = {"launch": launch, "wait": wait, "trace": trace}


def evaluate(suite, config):
    rows = []
    for case in suite["cases"]:
        if case["kind"] == "live":
            rows.append({"id": case["id"], "family": case["family"], "split": case["split"], "status": case["status"]})
            continue
        ok, before, after = KINDS[case["kind"]](case, suite, config)
        rows.append({"id": case["id"], "family": case["family"], "split": case["split"],
                     "status": "pass" if ok else "FAIL", "before": before, "after": after})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    suite = json.loads((ROOT / "evals/cases.json").read_text())
    rows = evaluate(suite, bundle.load_config())
    if args.json:
        print(json.dumps(rows, indent=1))
    else:
        for row in rows:
            before, after = row.get("before"), row.get("after")
            change = f"{before:>12,} -> {after:>12,}  {100 * (after / before - 1):+6.1f}%" if before else ""
            print(f"{row['status']:8} {row['split']:8} {row['id']:15} {change}")
        for split in ("dev", "holdout"):
            for family in dict.fromkeys(r["family"] for r in rows if r["split"] == split and r.get("before")):
                part = [r for r in rows if r["family"] == family]
                before, after = sum(r["before"] for r in part), sum(r["after"] for r in part)
                print(f"{split:8} {family:24} {100 * (after / before - 1):+6.1f}% modeled tokens, {len(part)} cases")
    return any(row["status"] == "FAIL" for row in rows)


if __name__ == "__main__":
    raise SystemExit(main())
