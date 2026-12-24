#!/usr/bin/env python3
"""Offline router efficiency cases. Launches nothing.

Launch cases run the real planner and check flags, then replay measured request counts without the dropped
listings. Run and wait cases replay measured context sizes under the written dispatch rule. Token results are
counterfactual estimates that assume the same work. They do not measure answer quality.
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


def run(case, suite, _config, reload=None):
    rule = suite["handoff"]
    reload = rule["reload"] if reload is None else reload
    n, start, end = case["direct_requests"], case["start_k"] * 1000, case["end_k"] * 1000
    contexts = [start + (end - start) * i / max(1, n - 1) for i in range(n)]
    before, after, base = sum(contexts), 0, None
    for index, context in enumerate(contexts):
        if base is None and index >= rule["direct_calls"] and context >= rule["context_threshold"]:
            base = context
            after += rule["controller_requests"] * context + rule["reload_requests"] * (rule["worker_start"] + reload)
        after += context if base is None else min(context, rule["worker_start"] + reload + context - base)
    return (base is not None) == case["expect_handoff"], round(before), round(after)


def wait(case, _suite, _config):
    context = case["context_k"] * 1000
    return True, case["waits"] * context, context


KINDS = {"launch": launch, "run": run, "wait": wait}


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
