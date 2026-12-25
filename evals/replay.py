#!/usr/bin/env python3
"""Measure router-governed controller turns in local Codex sessions. Prints counts only.

A turn is governed when its user message or tool calls name the router. Session text is read to classify
calls and is never printed or saved. Only sessions started in a named --cwd are read past their first line. Compare two date ranges to see whether a routing change helped.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess

ROUTER = re.compile(r"\$agent-orch-router|agent-orch-router/(?:SKILL|modes|references)")
WAITS = {"wait", "wait_agent", "sleep"}
# A sleep that is itself the command, not the word inside a search or a file name.
SLEEP = re.compile(r"""(?:^|(?<!\\)"|(?:\bcmd\s*:|\s-l?c)\s*\\?["'`]|[;&(\n]|\|\||\\n|\b(?:do|then)\b)\s*sleep\s+(\d+)""")
WORKER_CONTROLS = {"spawn_agent", "send_message", "followup_task", "list_agents", "list_agent_models"}
# Direct work past these is counted as late. The numbers only describe a session; no rule uses them.
THRESHOLD, DIRECT_CALLS = 100_000, 12


def lines(path):
    if path.suffix != ".zst":
        with path.open("rb") as handle:
            yield from handle
        return
    with subprocess.Popen(["zstd", "-dcq", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        yield from process.stdout


def kind(name, arguments):
    if name in WAITS or any(int(seconds) >= 3 for seconds in SLEEP.findall(arguments)):
        return "wait"
    if name == "write_stdin":  # Without input it only asks a running command for more output.
        try:
            return "direct" if json.loads(arguments).get("chars") else "wait"
        except (AttributeError, ValueError):
            return "direct"
    return "worker" if name in WORKER_CONTROLS else "direct"


def measure(job):
    path, since, until, folders = job
    total = dict.fromkeys(("sessions", "turns", "requests", "tokens", "wait_tokens", "late_direct_tokens"), 0)
    turn, pending, last = None, [], None

    def close():
        if turn and turn["router"] and turn["requests"]:
            total["turns"] += 1
            for key in turn.keys() - {"router", "run"}:
                total[key] += turn[key]

    records = lines(path)
    try:
        session = json.loads(next(records, b""))["payload"]
    except (KeyError, TypeError, ValueError):
        return total
    if session.get("cwd") not in folders or "subagent" in json.dumps(session.get("source")):
        records.close()
        return total
    total["sessions"] = 1
    for raw in records:
        if not any(mark in raw[:400] for mark in (b"task_started", b"token_count", b"_call", b'"message"')):
            continue
        try:
            record = json.loads(raw)
        except ValueError:
            continue
        if not since <= record.get("timestamp", "")[:10] <= until:
            continue
        payload = record.get("payload") or {}
        label = payload.get("type")
        if label == "task_started" or turn is None:
            close()
            turn = dict(router=False, run=0, requests=0, tokens=0, wait_tokens=0, late_direct_tokens=0)
        if label == "message" and payload.get("role") == "user":
            turn["router"] |= bool(ROUTER.search(json.dumps(payload.get("content"))))
        elif label in ("function_call", "custom_tool_call"):
            arguments = payload.get("arguments") or payload.get("input") or ""
            arguments = arguments if isinstance(arguments, str) else json.dumps(arguments)
            turn["router"] |= bool(ROUTER.search(arguments))
            pending.append(kind(payload.get("name"), arguments))
        elif label == "token_count" and payload.get("info"):
            used = payload["info"]["total_token_usage"]["total_tokens"]
            if used == last:
                continue
            last, request = used, payload["info"]["last_token_usage"]
            tokens, kinds, calls = request["input_tokens"] + request["output_tokens"], set(pending), len(pending)
            pending = []
            turn["requests"] += 1
            turn["tokens"] += tokens
            turn["run"] = turn["run"] + calls if kinds == {"direct"} else 0
            if kinds == {"wait"}:
                turn["wait_tokens"] += tokens
            if turn["run"] > DIRECT_CALLS and request["input_tokens"] >= THRESHOLD:
                turn["late_direct_tokens"] += tokens
    close()
    return total


def main():
    today = datetime.now(timezone.utc).date()  # Session timestamps are in UTC.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", action="append", required=True, help="project folder to include; repeatable")
    parser.add_argument("--sessions", type=Path, default=Path.home() / ".codex/sessions")
    parser.add_argument("--since", default=str(today - timedelta(days=30)))
    parser.add_argument("--until", default=str(today))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    # A session last written before the range cannot contain a turn inside it.
    first = date.fromisoformat(args.since)
    folders = {str(Path(folder).expanduser().resolve()) for folder in args.cwd}
    jobs = [(path, args.since, args.until, folders) for path in args.sessions.rglob("*.jsonl*")
            if datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).date() >= first]
    jobs.sort(key=lambda job: -job[0].stat().st_size)
    with ProcessPoolExecutor(args.workers) as pool:
        parts = list(pool.map(measure, jobs))
    total = {key: sum(part[key] for part in parts) for key in parts[0]} if parts else {}
    if total.get("tokens"):
        total["tokens_per_turn"] = total["tokens"] // total["turns"]
        for key in ("wait_tokens", "late_direct_tokens"):
            total[key.replace("tokens", "share")] = round(total[key] / total["tokens"], 3)
    print(json.dumps({"since": args.since, "until": args.until, **total}, indent=1))


if __name__ == "__main__":
    main()
