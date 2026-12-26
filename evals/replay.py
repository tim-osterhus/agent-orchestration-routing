#!/usr/bin/env python3
"""Measure router-governed controller turns in local Codex sessions. Prints counts only.

Counts tokens, waiting, late direct work, human interventions, retries, repeated reads and slow commands.
A turn is governed when its user message or tool calls name the router. Session text is read to classify
calls and is never printed or saved. Only sessions started in a named --cwd are read past their first line. Compare two date ranges to see whether a routing change helped.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from difflib import SequenceMatcher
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
MARKS = (b"task_started", b"token_count", b"_call", b'"message"', b"item_completed", b"turn_aborted", b'"compacted"')
READER = re.compile(r"\b(?:cat|sed -n|head|tail|nl)\b")
FILE = re.compile(r"[\w.~/@+-]*/[\w./@+-]*\.\w{1,5}\b|\b[\w-]+\.(?:md|py|ts|tsx|js|mjs|json|toml|yaml|yml|rs)\b")
SLOW_SECONDS, REREAD_CHARS, TOKENS_PER_CHAR = 60, 2_000, 0.265
COUNTS = ("requests", "tokens", "wait_tokens", "late_direct_tokens",
          "human_started", "midturn_messages", "question_replies", "interrupts", "turns_with_intervention",
          "commands", "failed_commands", "retries", "retries_failed_again", "retry_tokens",
          "rereads", "reread_carried_tokens", "slow_commands", "slow_seconds", "slow_wall_seconds")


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


def typed(payload):
    """Text a person sent. Codex labels each user-role message, so injected context and heartbeats drop out."""
    kinds = (payload.get("internal_chat_message_metadata_passthrough") or {}).get("content_item_kinds") or []
    return kinds[:1] == ["user.text"]


def text(content):
    return content if isinstance(content, str) else "".join(part.get("text", "") for part in content or [] if isinstance(part, dict))


def wall(spans):
    """Seconds covered by at least one span, so parallel commands count once."""
    covered, end = 0, 0
    for start, stop in sorted(spans):
        covered += max(0, stop - max(start, end))
        end = max(end, stop)
    return covered


def command(turn, item, start, seen):
    """Count one finished command. `seen` maps each file to the lines already read since the last compaction."""
    shell, ok = " ".join(item["command"][-1].split()), item["exit_code"] == 0
    output = item.get("aggregated_output") or ""
    seconds = item["duration"]["secs"] + item["duration"].get("nanos", 0) / 1e9
    turn["commands"] += 1
    turn["failed_commands"] += not ok
    if seconds >= SLOW_SECONDS:
        turn["slow_commands"] += 1
        turn["slow_seconds"] += seconds
        turn["spans"].append((start, start + seconds))
    # A retry closely resembles one of the last four commands, which failed in an earlier request.
    # Commands from the same request were sent together, before the model saw any failure. Each failure counts once.
    for index, (earlier, worked, request) in enumerate(turn["recent"]):
        if not worked and request < turn["requests"] and SequenceMatcher(None, earlier, shell[:400], autojunk=False).ratio() > 0.8:
            turn["retries"] += 1
            turn["retries_failed_again"] += not ok
            turn["retry_tokens"] += turn["context"]
            del turn["recent"][index]
            break
    turn["recent"] = [*turn["recent"][-3:], (shell[:400], ok, turn["requests"])]
    if ok and READER.search(shell):
        body, repeated = {row for row in output.split("\n") if len(row.strip()) > 25}, 0
        for name in set(FILE.findall(shell)):
            known = seen.setdefault(name, set())
            repeated = max(repeated, sum(len(row) for row in body if hash(row) in known))
            known.update(map(hash, body))
        if repeated >= REREAD_CHARS:
            turn["rereads"] += 1
            turn["repeated"].append((repeated * TOKENS_PER_CHAR, turn["requests"]))


def measure(job):
    path, since, until, folders = job
    total = dict.fromkeys(("sessions", "turns", *COUNTS), 0)
    turn, pending, last, seen = None, [], None, {}

    def settle():
        """Repeated text is sent again with every later request, until the turn ends or the context is compacted."""
        for tokens, request in turn["repeated"]:
            turn["reread_carried_tokens"] += round(tokens * (turn["requests"] - request))
        turn["repeated"] = []

    def close():
        if turn and turn["router"] and turn["requests"]:
            settle()
            turn["slow_wall_seconds"] = wall(turn["spans"])
            turn["turns_with_intervention"] = int(any(turn[key] for key in ("midturn_messages", "question_replies", "interrupts")))
            total["turns"] += 1
            for key in COUNTS:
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
        if not any(mark in raw[:600] for mark in MARKS):
            continue
        try:
            record = json.loads(raw)
        except ValueError:
            continue
        if record.get("type") == "compacted":
            seen = {}
            if turn:
                settle()
            continue
        if not since <= record.get("timestamp", "")[:10] <= until:
            continue
        payload = record.get("payload") or {}
        label = payload.get("type")
        if label == "task_started" or turn is None:
            close()
            turn = dict.fromkeys(COUNTS, 0) | dict(router=False, run=0, context=0, spans=[], recent=[], repeated=[])
        if label == "message" and payload.get("role") == "user":
            turn["router"] |= bool(ROUTER.search(json.dumps(payload.get("content"))))
            if typed(payload):
                reply = text(payload.get("content")).lstrip().startswith("<send_user_message_question_reply")
                if reply or turn["requests"]:
                    turn["question_replies" if reply else "midturn_messages"] += 1
                else:
                    turn["human_started"] = 1
        elif label == "turn_aborted":
            turn["interrupts"] += payload.get("reason") == "interrupted"
        elif label == "item_completed":
            item = payload.get("item") or {}
            if item.get("type") == "CommandExecution" and item.get("command") and item.get("duration"):
                command(turn, item, payload.get("started_at_ms", 0) / 1000, seen)
            elif item.get("type") == "FileChange":
                changed = {Path(name).name for name in item.get("changes") or {}}
                seen = {name: known for name, known in seen.items() if Path(name).name not in changed}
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
            turn["context"] = request["input_tokens"]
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
        total["interventions_per_turn"] = round(
            (total["midturn_messages"] + total["question_replies"] + total["interrupts"]) / total["turns"], 2)
        for key in ("slow_seconds", "slow_wall_seconds"):
            total[key] = round(total[key])
    print(json.dumps({"since": args.since, "until": args.until, **total}, indent=1))


if __name__ == "__main__":
    main()
