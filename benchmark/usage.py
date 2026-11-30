#!/usr/bin/env python3
"""Record each benchmark invocation's platform-reported usage into the fixture's telemetry (ABSD playbook PIPE-8).

The dispatching harness (benchmark/runner/pipeline.workflow.js) labels every agent it starts
`<fixture>|<cycle>|<agent>|<step>|<level>|<model>|<n>`. After the run, this tool reads the workflow's journal
(label → agent id) and each agent's transcript (the usage the platform reported on every model response), and
records one `invocation` event per agent with `absd/tooling/metrics.py record` into
`<repo>/absd-project/metrics/<cycle>.json` — the validated writer, never a hand edit. Owner answers (agent `owner`) are
not pipeline invocations and are skipped.

tokens = FRESH tokens: input + cache creation + output, summed over the agent's responses (what the platform reported,
never estimated). Cache reads are not cost growth: they are kept apart. Every agent's split — input, cache_creation,
cache_read, output — goes to <run-dir>/usage.json (owner answers included, flagged "owner"), rewritten whole on each
run and keyed by agent id, so score.py can read the cost of a run that stopped before any event was recorded.
duration_s = last minus first transcript timestamp. result = halt / blocked when the worker's reply says HALTED /
BLOCKED, else done.

usage:
  usage.py --run-dir <workflow transcript dir> --repo tally=/path/to/tally --repo shelf=/path/... [--dry-run]
  usage.py --run-dir <dir> --sidecar-only          write <run-dir>/usage.json, record nothing

Exit code: 0 recorded, 1 an invocation could not be recorded, 2 usage error. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
METRICS = os.path.join(os.path.dirname(HERE), "absd", "tooling", "metrics.py")
LABEL = re.compile(r"^(?P<fixture>[a-z0-9-]+)\|(?P<cycle>C\d{3})\|(?P<agent>[a-z]+)\|(?P<step>[a-z-]+)\|"
                   r"(?P<level>strongest|balanced|fast)\|(?P<model>[A-Za-z0-9._:/-]+)\|(?P<n>[\d.]+)$")


def stamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


PARTS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
SHORT = {"input_tokens": "input", "cache_creation_input_tokens": "cache_creation",
         "cache_read_input_tokens": "cache_read", "output_tokens": "output"}


def agent_split(path: str) -> tuple[dict, int, str]:
    """({input, cache_creation, cache_read, output}, duration_s, first timestamp) of one agent transcript."""
    split, times = {SHORT[k]: 0 for k in PARTS}, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if entry.get("timestamp"):
                times.append(stamp(entry["timestamp"]))
            usage = (entry.get("message") or {}).get("usage") if isinstance(entry.get("message"), dict) else None
            if entry.get("type") == "assistant" and usage:
                for k in PARTS:
                    split[SHORT[k]] += int(usage.get(k) or 0)
    duration = int((max(times) - min(times)).total_seconds()) if len(times) > 1 else 0
    start = min(times).strftime("%Y-%m-%dT%H:%M:%SZ") if times else ""
    return split, duration, start


def fresh(split: dict) -> int:
    return split["input"] + split["cache_creation"] + split["output"]


def agent_usage(path: str) -> tuple[int, int, str]:
    split, duration, start = agent_split(path)
    return fresh(split), duration, start


def read_journal(run_dir: str) -> tuple[dict, dict]:
    journal = os.path.join(run_dir, "journal.jsonl")
    started, results = {}, {}
    with open(journal, encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue   # a run cut off mid-write leaves a partial last line
            if entry.get("type") == "started":
                started[entry["agentId"]] = entry.get("label", "")
            elif entry.get("type") == "result":
                results[entry["agentId"]] = entry.get("result")
    return started, results


def collect(run_dir: str) -> list[dict]:
    """One row per labelled agent of the run (owner answers flagged): label parts, split, duration, start."""
    started, results = read_journal(run_dir)
    rows = []
    for agent_id, label in started.items():
        m = LABEL.match(label)
        if not m:
            continue
        transcript = os.path.join(run_dir, f"agent-{agent_id}.jsonl")
        split, duration, start = agent_split(transcript) if os.path.isfile(transcript) else (None, 0, "")
        rows.append({"agent_id": agent_id, "label": label, "fixture": m["fixture"], "cycle": m["cycle"],
                     "agent": m["agent"], "step": m["step"], "owner": m["agent"] == "owner",
                     "finished": agent_id in results, "split": split, "duration_s": duration, "at": start})
    return sorted(rows, key=lambda r: (r["at"], r["agent_id"]))


def write_sidecar(run_dir: str, rows: list[dict]) -> str:
    path = os.path.join(run_dir, "usage.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"schema": 1, "run_dir": os.path.abspath(run_dir), "agents": rows}, f, indent=1, sort_keys=True)
        f.write("\n")
    return path


def summarize(rows: list[dict], fixture: str) -> dict:
    """Cost of one fixture from sidecar rows: fresh tokens, cache reads and owner calls apart (score.py)."""
    mine = [r for r in rows if r["fixture"] == fixture]
    pipeline = [r for r in mine if not r["owner"]]
    known = [r for r in pipeline if r["split"]]
    return {"invocations": len(pipeline), "owner_calls": len(mine) - len(pipeline),
            "fresh_tokens": sum(fresh(r["split"]) for r in known),
            "cache_read_tokens": sum(r["split"]["cache_read"] for r in known),
            "owner_fresh_tokens": sum(fresh(r["split"]) for r in mine if r["owner"] and r["split"]),
            "duration_s": sum(r["duration_s"] for r in pipeline),
            "token_coverage": round(100.0 * len(known) / len(pipeline), 1) if pipeline else None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--repo", action="append", default=[], metavar="FIXTURE=PATH")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sidecar-only", action="store_true", help="write <run-dir>/usage.json and record nothing")
    args = parser.parse_args(argv)
    repos = {}
    if not args.repo and not args.sidecar_only:
        print("::error::--repo fixture=path is required (or --sidecar-only)")
        return 2
    for item in args.repo:
        name, sep, path = item.partition("=")
        if not sep or not os.path.isdir(path):
            print(f"::error::--repo {item!r}: use fixture=/existing/path")
            return 2
        repos[name] = path
    if not os.path.isfile(os.path.join(args.run_dir, "journal.jsonl")):
        print(f"::error::{os.path.join(args.run_dir, 'journal.jsonl')} not found")
        return 2
    _, results = read_journal(args.run_dir)
    collected = collect(args.run_dir)
    print(f"usage sidecar: {write_sidecar(args.run_dir, collected)}")
    if args.sidecar_only:
        return 0
    rows, failed = [], 0
    for row in collected:
        if row["owner"] or row["fixture"] not in repos:
            continue
        if row["split"] is None:
            print(f"::warning::{row['label']}: no transcript — recorded without tokens")
        reply = results.get(row["agent_id"])
        text = reply if isinstance(reply, str) else json.dumps(reply or "")
        result = "halt" if re.search(r"\bHALTED\b", text) else "blocked" if re.search(r"\bBLOCKED\b", text) else \
            "done" if reply is not None else "interrupted"
        m = LABEL.match(row["label"])
        event = {"kind": "invocation", "agent": m["agent"], "step": m["step"], "level": m["level"], "model": m["model"],
                 "duration_s": row["duration_s"], "result": result}
        if row["split"] and fresh(row["split"]):
            event["tokens"] = fresh(row["split"])
        rows.append((row["at"], row["fixture"], row["cycle"], event))
    for start, fixture, cycle, event in sorted(rows, key=lambda r: r[0]):
        path = os.path.join(repos[fixture], "absd-project", "metrics", f"{cycle}.json")
        cmd = [sys.executable, "-B", METRICS, "record", "--file", path, "--cycle", cycle,
               "--context", os.path.join(repos[fixture], "absd-project", "context.md"), "--event", json.dumps(event)]
        if start:
            cmd += ["--at", start]
        if args.dry_run:
            print(" ".join(cmd))
            continue
        done = subprocess.run(cmd, capture_output=True, text=True)
        if done.returncode != 0:
            failed += 1
            print(f"::error::{fixture} {cycle} {event['agent']}·{event['step']}: {done.stdout.strip()} {done.stderr.strip()}")
    known = sum(1 for *_, e in rows if "tokens" in e)
    print(f"{len(rows)} invocations, tokens known for {known}; {failed} not recorded")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
