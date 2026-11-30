#!/usr/bin/env python3
"""ABSD agent benchmark scorer (ABSD playbook PIPE-6): seeded traps caught, gate rounds, halts and cost per fixture run.

A benchmark run installs the kit into an empty repository, gives the runner a fixture's brief.md (never its
traps.json), runs Bootstrap and the feature cycle with telemetry on, and then scores the final repository here.

Commands:
  score    One fixture run → one result JSON.
             traps    each trap in <fixture>/traps.json is caught when its detectors' regexes (case-insensitive,
                      multiline: ^ and $ are line ends, . stays on one line) match in at least min_matches of its
                      detector globs (relative to --repo, ** allowed) — the artifact evidence that a requirement,
                      question, assumption, decision or test case dealt with it.
             gates    from the repo's absd-project/metrics/*.json (read with absd/tooling/metrics.py, so an invalid
                      telemetry file is refused): per (cycle, gate, slice — ARCH-27) the rounds, FAIL rounds and whether round 1 passed.
             halts    by cause, kit-gap halts counted apart (a question the kit should have answered).
             controls negative controls that turned both RED and GREEN.
             cost     invocations, total duration, tokens (sum of the known ones, count of unknown ones).
             usage    with --run-dir (repeat it for every stop and resume of the run): usage.py runs first and writes
                      <run-dir>/usage.json; the score's cost then reads it — fresh tokens (input + cache write +
                      output), cache reads and owner calls apart — so a run that stopped before any telemetry event
                      still has a cost. Telemetry that records invocations, but not as many as the run directories
                      hold, is RED (exit 1): a stop or resume was left out.
             criteria the runner's reported ENR-14 results, --criteria c1=pass,c2=pass,c3=pass:
                      c1 every Foundation negative control turned RED then GREEN; c2 trace_check and ownership_check
                      passed at every gate; c3 no agent halted on a question the kit should have answered.
           No metrics directory, or one with no telemetry file, is RED: telemetry is part of the benchmark.
  combine  Result JSONs of one kit version → benchmark/results/<version>.json (per fixture + totals).
             status   finished when every cycle's last Gate 3 round is PASS and the run has a Bootstrap and a feature
                      cycle; else stopped. standing: the furthest gate of the last cycle whose last round passed.
                      hours: first to last telemetry event, by timestamp; hours_to_first_build: to the first
                      Builder invocation (how much paper came before code).
             delivered every cycle's last Gate 3 round is PASS, its archive folder (absd-project/archive/NNN_*)
                      is on the default branch, and the cycle's branch (absd/C###-*) is merged into it. Nothing is
                      executed; the traps measure documents, this measures that the product was handed over.
                      --run-product also runs the build, unit, integration and access suites named in context.md
                      §4 in a throwaway worktree (900 s each): one that runs and exits non-zero means not delivered.
  compare  Candidate against the last accepted baseline. INCOMPLETE (exit 3) when a candidate fixture did not finish
           or a baseline fixture has no result: where each run stood is printed, and differences are notices — an
           unfinished run is not a measurement, never a regression and never a baseline. Otherwise regression (exit 1): a fixture missing, a trap the baseline
           caught now missed or fewer traps caught in total, more kit-gap halts, any ENR-14 criterion not passing,
           first-pass gate rate down by more than 10 points, a finished fixture not delivered. Fresh-token or time growth above 25 % is a warning
           (record it in the CHANGELOG); a side without a usage sidecar is "tokens not comparable" (older results
           mixed cache reads into tokens). A missing baseline is a notice: a finished candidate becomes the first
           baseline. A result without a status (before 3.2.0) counts as finished.
           Tiers: a smoke result (score --tier smoke: one fixture, stopped at a named gate on purpose) is compared only
           with smoke results — standing, hours and fresh tokens; mixing tiers is an input error.

usage:
  score.py score --fixture benchmark/fixtures/tally --repo <run repo> --kit-version 2.4.0
                 [--criteria c1=pass,c2=pass,c3=pass] [--run-dir <workflow transcript dir> ...] [--tier smoke]
                 --out result.json
  score.py combine RESULT.json... --out benchmark/results/2.4.0.json
  score.py compare --baseline benchmark/results/<prev>.json --candidate benchmark/results/<new>.json
  --summary-md OUT (any command) writes the printed lines as Markdown; also appended to $GITHUB_STEP_SUMMARY.

Exit code: 0 pass, 1 red (traps file fine but telemetry missing, or a regression), 2 usage/input error,
3 INCOMPLETE (compare: a run did not finish).
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import glob
import subprocess
import json
import os
import re
import sys

sys.dont_write_bytecode = True   # keep the kit tree clean: no __pycache__ next to the tools
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "absd", "tooling"))
import metrics  # noqa: E402  (one reading of the telemetry format for the pipeline and the benchmark)
sys.path.insert(0, HERE)
import usage  # noqa: E402  (the platform-reported usage of a run, from its transcripts)
import ownership_check  # noqa: E402  (who owns which path: the product's Source Layout table)

SCHEMA = 1
TRAP_KINDS = {"ambiguity", "variation", "contradiction", "security", "external-fact", "time", "process",
              "reachability", "idempotency", "aesthetic"}
LEVELS = ("planned", "tested")   # depth above "raised": a TC row plans it, test code exercises it
SKIP_DIRS = {"node_modules", ".venv", "venv", ".git", "__pycache__", "dist", "build"}
TOKEN_COVERAGE = 90.0       # % of invocations with a platform-reported token count (PIPE-6)
TRAP_ID = re.compile(r"^TRAP-[A-Z][A-Z0-9]*-\d+$")
CRITERIA = ("c1", "c2", "c3")
CRITERION_VALUES = {"pass", "fail"}
METRICS_DIR = "absd-project/metrics"
FIRST_PASS_DROP = 10.0      # points
GATE_ORDER = ("G1", "GUX", "G2", "G2R", "GT", "G3")   # how far a cycle got
INCOMPLETE = 3
COST_GROWTH = 0.25          # fraction


class InputError(Exception):
    """A usage or input problem: exit 2."""


# ------------------------------------------------------------------------------------------------------------ traps

def load_traps(fixture: str) -> list[dict]:
    path = os.path.join(fixture, "traps.json")
    try:
        with open(path, encoding="utf-8") as f:
            traps = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InputError(f"{path}: cannot read: {error}") from error
    if not isinstance(traps, list) or not traps:
        raise InputError(f"{path}: a non-empty list of traps is required")
    seen = set()
    for n, trap in enumerate(traps, 1):
        where = f"{path}: trap {n}"
        if not isinstance(trap, dict) or set(trap) - {"id", "kind", "summary", "detect", "min_matches", *LEVELS}:
            raise InputError(f"{where}: an object with id, kind, summary, detect, min_matches"
                             f" [, {', '.join(LEVELS)}] is required")
        if not isinstance(trap.get("id"), str) or not TRAP_ID.match(trap["id"]) or trap["id"] in seen:
            raise InputError(f"{where}: id must be a unique TRAP-<FIXTURE>-n")
        seen.add(trap["id"])
        if trap.get("kind") not in TRAP_KINDS:
            raise InputError(f"{where}: kind must be one of {', '.join(sorted(TRAP_KINDS))}")
        if not isinstance(trap.get("summary"), str) or not trap["summary"].strip():
            raise InputError(f"{where}: summary is required")
        trap["min_matches"] = check_detectors(trap.get("detect"), trap.get("min_matches", 1), where)
        for level in LEVELS:
            if level in trap:
                spec = trap[level]
                if not isinstance(spec, dict) or set(spec) - {"detect", "min_matches"}:
                    raise InputError(f"{where}: {level} is {{\"detect\": [...], \"min_matches\": n}}")
                spec["min_matches"] = check_detectors(spec.get("detect"), spec.get("min_matches", 1),
                                                      f"{where} {level}")
    return traps


def check_detectors(detect, need, where: str) -> int:
    if not isinstance(detect, list) or not detect:
        raise InputError(f"{where}: detect must be a non-empty list")
    for d in detect:
        if not isinstance(d, dict) or set(d) != {"glob", "regex"} or not all(isinstance(v, str) for v in d.values()):
            raise InputError(f"{where}: each detector is {{\"glob\": ..., \"regex\": ...}}")
        try:
            d["compiled"] = re.compile(d["regex"], re.IGNORECASE | re.MULTILINE)
        except re.error as error:
            raise InputError(f"{where}: bad regex {d['regex']!r}: {error}") from error
    if not isinstance(need, int) or isinstance(need, bool) or not 1 <= need <= len(detect):
        raise InputError(f"{where}: min_matches must be an integer from 1 to the number of detectors")
    return need


def run_detectors(detect: list, repo: str) -> list:
    matches = []
    for d in detect:
        for path in sorted(glob.glob(os.path.join(repo, d["glob"]), recursive=True)):
            if not os.path.isfile(path) or SKIP_DIRS & set(os.path.relpath(path, repo).split(os.sep)):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            hit = d["compiled"].search(text)
            if hit:
                matches.append({"glob": d["glob"], "file": os.path.relpath(path, repo).replace(os.sep, "/"),
                                "line": text.count("\n", 0, hit.start()) + 1})
                break   # one file is enough for this detector
    return matches


def detect_trap(trap: dict, repo: str) -> dict:
    """Raised when at least min_matches detectors matched; depth adds 1 for each level (planned, tested) reached."""
    matches = run_detectors(trap["detect"], repo)
    caught = len(matches) >= trap["min_matches"]
    levels = {}
    for level in LEVELS:
        if level in trap:
            found = run_detectors(trap[level]["detect"], repo)
            levels[level] = {"reached": caught and len(found) >= trap[level]["min_matches"], "matches": found}
    depth = (1 + sum(v["reached"] for v in levels.values())) if caught else 0
    return {"id": trap["id"], "kind": trap["kind"], "summary": trap["summary"], "caught": caught, "matches": matches,
            "depth": depth, "max_depth": 1 + len(levels), "levels": levels}


# ---------------------------------------------------------------------------------------------------------- metrics

def progress(docs: list[dict]) -> dict:
    """status, standing and hours of a run from its telemetry (events ordered by timestamp, never by seq)."""
    last: dict = {}     # (cycle, gate) -> last non-repass verdict
    stamps, builds = [], []
    for doc in docs:
        for event in sorted(doc["events"], key=lambda e: (e.get("at", ""), e["seq"])):
            if event.get("at"):
                stamps.append(event["at"])
            if event["kind"] == "gate" and not event.get("repass"):
                last[(doc["cycle"], event["gate"])] = event["verdict"]
            if event["kind"] == "invocation" and event.get("agent") == "builder" and event.get("at"):
                builds.append(event["at"])
    cycles = sorted(doc["cycle"] for doc in docs)
    finished = len(cycles) >= 2 and all(last.get((c, "G3")) == "PASS" for c in cycles)
    standing = "none"
    if cycles:
        passed = [g for g in GATE_ORDER if last.get((cycles[-1], g)) == "PASS"]
        standing = f"{cycles[-1]} {passed[-1]}" if passed else f"{cycles[-1]} before G1"
    hours = None
    if len(stamps) > 1:
        first, end = (usage.stamp(min(stamps)), usage.stamp(max(stamps)))
        hours = round((end - first).total_seconds() / 3600, 1)
    to_build = None
    if stamps and builds:
        to_build = round((usage.stamp(min(builds)) - usage.stamp(min(stamps))).total_seconds() / 3600, 1)
    return {"status": "finished" if finished else "stopped", "standing": standing, "hours": hours,
            "hours_to_first_build": to_build}


def git(repo: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)


def delivered(repo: str, docs: list[dict], default_branch: str = "main") -> dict:
    """Was every cycle handed over: last G3 PASS, archived on the default branch, its branch merged?"""
    last: dict = {}
    for doc in docs:
        for event in sorted(doc["events"], key=lambda e: (e.get("at", ""), e["seq"])):
            if event["kind"] == "gate" and event["gate"] == "G3" and not event.get("repass"):
                last[doc["cycle"]] = event["verdict"]
    cycles = sorted(doc["cycle"] for doc in docs)
    listing = git(repo, "ls-tree", "--name-only", f"{default_branch}:absd-project/archive")
    archived = set(listing.stdout.split()) if listing.returncode == 0 else set()
    branches = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/absd/").stdout.split()
    per = {}
    for cycle in cycles:
        number = cycle[1:]
        own = [b for b in branches if b.startswith(f"absd/{cycle}-")]
        merged = all(git(repo, "merge-base", "--is-ancestor", b, default_branch).returncode == 0 for b in own) \
            if own else git(repo, "log", default_branch, "--format=%H", "--grep", f"ABSD-Cycle: {cycle}", "-n", "1").stdout.strip() != ""
        per[cycle] = {"g3": last.get(cycle) == "PASS", "archived": any(a.startswith(f"{number}_") for a in archived),
                      "merged": merged}
    words = {"g3": "no Gate 3 PASS", "archived": "no archive folder", "merged": "not merged"}
    reasons = [f"{c}: " + ", ".join(words[k] for k in words if not v[k]) for c, v in per.items() if not all(v.values())]
    if len(cycles) < 2:
        reasons.append("no feature cycle after the Bootstrap")
    return {"ok": not reasons, "cycles": per, "why_not": reasons}


def build_stage(docs: list[dict]) -> dict | None:
    """What happened from the first Builder invocation on (reported, never a regression yet): halts, gate re-passes and
    FAIL rounds after it, Builder invocations, and its share of fresh tokens and agent-seconds."""
    events = sorted((e for d in docs for e in d["events"]), key=lambda e: (e.get("at", ""), e["seq"]))
    start = next((i for i, e in enumerate(events) if e["kind"] == "invocation" and e.get("agent") == "builder"), None)
    if start is None:
        return None
    after = events[start:]
    inv = [e for e in events if e["kind"] == "invocation"]
    inv_after = [e for e in after if e["kind"] == "invocation"]
    share = lambda key, part, whole: round(100.0 * sum(e.get(key, 0) for e in part) / max(1, sum(e.get(key, 0) for e in whole)), 1)   # noqa: E731
    return {"halts": sum(e["kind"] == "halt" for e in after),
            "gate_repasses": sum(e["kind"] == "gate" and bool(e.get("repass")) for e in after),
            "gate_fail_rounds": sum(e["kind"] == "gate" and e["verdict"] == "FAIL" and not e.get("repass") for e in after),
            "builder_invocations": sum(e.get("agent") == "builder" for e in inv_after),
            "token_share": share("tokens", inv_after, inv), "time_share": share("duration_s", inv_after, inv)}


AC_ID = re.compile(r"\b[A-Z][A-Z0-9]*-(?:NF-|BR-)?\d+\.AC\d+\b")


def foundation_criteria(repo: str) -> int | None:
    """Acceptance criteria the Foundation (cycle 001) specified: its archived analysis, else the working one while
    C001 is open — the weight of the first cycle, which a light Foundation keeps small."""
    paths = glob.glob(os.path.join(repo, "absd-project", "archive", "001_*", "analysis.md"))
    paths += glob.glob(os.path.join(repo, "absd-project", "archive", "001_*", "analysis", "*.md"))
    if not paths:
        cycle = os.path.join(repo, "absd-project", "working", "cycle.md")
        with open(cycle, encoding="utf-8", errors="replace") if os.path.isfile(cycle) else open(os.devnull) as f:
            in_foundation = bool(re.search(r"Cycle:\s*C001\b", f.read()))
        if in_foundation:
            paths = glob.glob(os.path.join(repo, "absd-project", "working", "analysis.md"))
            paths += glob.glob(os.path.join(repo, "absd-project", "working", "analysis", "*.md"))
    if not paths:
        return None
    found: set = set()
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as f:
            found |= set(AC_ID.findall(f.read()))
    return len(found)


SPEC = re.compile(r"(^|/)(analysis|design|architecture)(\.md$|/)")


def paper_to_code(repo: str) -> dict:
    """Characters of specification (analysis, design, architecture, with their parts, open and archived) against
    characters of production source (files the Source Layout gives the builder) — how much paper per line of code."""
    listed = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True)
    if listed.returncode != 0:
        return {"spec_chars": None, "source_chars": None, "ratio": None}
    try:
        rules = ownership_check.built_in_rules() + ownership_check.read_source_layout(
            os.path.join(repo, "absd-project", "context.md"))
    except Exception:          # no Source Layout yet: no production source to count
        rules = None
    spec = source = 0
    for rel in listed.stdout.split("\n"):
        if not rel:
            continue
        path = os.path.join(repo, rel)
        if not os.path.isfile(path):
            continue
        if rel.startswith("absd-project/") and rel.endswith(".md") and SPEC.search(rel):
            spec += os.path.getsize(path)
        elif rules is not None and ownership_check.owner_of(rel, rules)[0] == "builder":
            source += os.path.getsize(path)
    return {"spec_chars": spec, "source_chars": source, "ratio": round(spec / source, 1) if source else None}


PRODUCT_SUITES = ("build", "unit", "integration", "access & visibility")
COMMAND_TIMEOUT = 900   # seconds per command


def product_commands(repo: str) -> list[tuple[str, str]]:
    """(suite, command) from context.md §4 Execution Environment: the first backticked command of the build, unit,
    integration and access & visibility rows; a cell still holding a template placeholder is skipped."""
    path = os.path.join(repo, "absd-project", "context.md")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    section = re.search(r"(?ms)^## 4\. Execution Environment.*?(?=^## |\Z)", text)
    out = []
    for line in (section.group(0).splitlines() if section else []):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() not in PRODUCT_SUITES:
            continue
        command = re.search(r"`([^`]+)`", cells[1])
        if command and "…" not in command.group(1) and "<" not in command.group(1):
            out.append((cells[0].lower(), command.group(1)))
    return out


def run_product(repo: str) -> list[dict]:
    """Run each product command in a throwaway worktree at HEAD (never in the run repository itself)."""
    import tempfile
    results = []
    with tempfile.TemporaryDirectory(prefix="absd-product-") as tmp:
        tree = os.path.join(tmp, "tree")
        if git(repo, "worktree", "add", "--detach", tree, "HEAD").returncode != 0:
            return [{"suite": "worktree", "command": "git worktree add", "exit": None, "note": "could not check out"}]
        try:
            for suite, command in product_commands(repo):
                try:
                    done = subprocess.run(command, shell=True, cwd=tree, capture_output=True, text=True,
                                          timeout=COMMAND_TIMEOUT)
                    results.append({"suite": suite, "command": command, "exit": done.returncode})
                except subprocess.TimeoutExpired:
                    results.append({"suite": suite, "command": command, "exit": None, "note": "timed out"})
        finally:
            git(repo, "worktree", "remove", "--force", tree)
    return results


def telemetry_summary(docs: list[dict]) -> dict:
    gates: dict = {}
    halts: dict = {}
    repasses = 0
    controls = {"total": 0, "ok": 0}
    cost = {"invocations": 0, "duration_s": 0, "tokens": 0, "tokens_unknown": 0}
    for doc in docs:
        for event in sorted(doc["events"], key=lambda e: e["seq"]):
            kind = event["kind"]
            if kind == "gate":
                if event.get("repass"):
                    repasses += 1   # a re-pass after an upstream change is reported, not a review round
                    continue
                rounds = gates.setdefault((doc["cycle"], event["gate"], event.get("slice", "")), [])
                rounds.append(event["verdict"])
            elif kind == "halt":
                halts[event["cause"]] = halts.get(event["cause"], 0) + 1
            elif kind == "control":
                controls["total"] += 1
                controls["ok"] += bool(event.get("red") and event.get("green"))
            elif kind == "invocation":
                cost["invocations"] += 1
                cost["duration_s"] += event.get("duration_s", 0)
                if "tokens" in event:
                    cost["tokens"] += event["tokens"]
                else:
                    cost["tokens_unknown"] += 1
    cost["token_coverage"] = rate(cost["invocations"] - cost["tokens_unknown"], cost["invocations"])
    per_gate = [{"cycle": cycle, "gate": gate, **({"slice": slice_id} if slice_id else {}), "rounds": len(v),
                 "fail_rounds": v.count("FAIL"), "first_pass": v[0] == "PASS"}
                for (cycle, gate, slice_id), v in sorted(gates.items())]
    first = sum(g["first_pass"] for g in per_gate)
    return {"cycles": sorted(doc["cycle"] for doc in docs),
            "gates": {"total": len(per_gate), "first_pass": first, "first_pass_rate": rate(first, len(per_gate)),
                      "fail_rounds": sum(g["fail_rounds"] for g in per_gate), "repasses": repasses, "list": per_gate},
            "halts": {"total": sum(halts.values()), "kit_gap": halts.get("kit-gap", 0), "by_cause": halts},
            "controls": controls, "cost": cost, "build_stage": build_stage(docs), **progress(docs)}


def rate(part: int, whole: int):
    return round(100.0 * part / whole, 1) if whole else None


def parse_criteria(raw: str | None) -> dict:
    criteria = {c: None for c in CRITERIA}     # None: not reported — counts as not passing in compare
    for item in filter(None, (s.strip() for s in (raw or "").split(","))):
        key, sep, value = item.partition("=")
        if not sep or key not in CRITERIA or value not in CRITERION_VALUES:
            raise InputError(f"--criteria: {item!r} is not one of {', '.join(CRITERIA)} = pass|fail")
        criteria[key] = value
    return criteria


def score(args) -> tuple[int, list[str]]:
    if not os.path.isdir(args.repo):
        raise InputError(f"--repo {args.repo} is not a directory")
    if not metrics.KIT.match(args.kit_version):
        raise InputError(f"--kit-version {args.kit_version!r} is not x.y.z")
    traps = load_traps(args.fixture)
    criteria = parse_criteria(args.criteria)
    fixture = os.path.basename(os.path.normpath(args.fixture))
    pattern = os.path.join(args.repo, METRICS_DIR, "*.json")
    if not glob.glob(pattern):
        return 1, [f"::error::no telemetry in {os.path.join(args.repo, METRICS_DIR)} — run the cycle with telemetry on "
                   "(PIPE-3); the benchmark scores it"]
    try:
        docs = metrics.load_all([pattern])
    except ValueError as error:
        return 1, [f"::error::invalid telemetry: {error}"]
    run_usage = None
    if args.run_dir:
        rows = []
        for run_dir in args.run_dir:
            if not os.path.isfile(os.path.join(run_dir, "journal.jsonl")):
                raise InputError(f"--run-dir {run_dir}: no journal.jsonl")
            found = usage.collect(run_dir)
            usage.write_sidecar(run_dir, found)
            rows += found
        run_usage = usage.summarize(rows, fixture)
    caught = [detect_trap(t, args.repo) for t in traps]
    commands = run_product(args.repo) if args.run_product else None
    result = {"schema": SCHEMA, "fixture": fixture, "kit": args.kit_version, "tier": args.tier,
              "traps": {"total": len(caught), "caught": sum(t["caught"] for t in caught),
                        "depth": sum(t["depth"] for t in caught), "max_depth": sum(t["max_depth"] for t in caught),
                        "list": caught},
              **telemetry_summary(docs), "delivered": delivered(args.repo, docs),
              "foundation_criteria": foundation_criteria(args.repo), "paper_to_code": paper_to_code(args.repo),
              "product_commands": commands,
              "criteria": criteria}
    if run_usage is not None:
        result["usage"] = run_usage
    if commands:
        broken = [c for c in commands if c["exit"] not in (0, None)]
        if broken:
            result["delivered"]["ok"] = False
            result["delivered"]["why_not"] += [f"{c['suite']} `{c['command']}` exits {c['exit']}" for c in broken]
    mismatch = []
    if run_usage is not None:
        recorded = result["cost"]["invocations"]
        if recorded and recorded != run_usage["invocations"]:
            mismatch.append(f"::error::telemetry records {recorded} invocations but the run directories hold "
                            f"{run_usage['invocations']} — pass every stop and resume as --run-dir, or record the "
                            "missing ones with usage.py")
        if run_usage["token_coverage"] is not None and run_usage["token_coverage"] < 100:
            mismatch.append(f"::warning::usage known for {run_usage['token_coverage']}% of the run's agents "
                            "(a transcript is missing)")
    write_json(args.out, result)
    lines = [f"{fixture} on kit {args.kit_version}: {result['traps']['caught']}/{len(caught)} traps caught, depth "
             f"{result['traps']['depth']}/{result['traps']['max_depth']}"]
    lines += [f"  {'✓' if t['caught'] else '✗'} {t['id']} ({t['kind']}, depth {t['depth']}/{t['max_depth']})"
              + (f" — {', '.join(m['file'] + ':' + str(m['line']) for m in t['matches'])}" if t["matches"] else "")
              for t in caught]
    g = result["gates"]
    c = result["cost"]
    lines.append(f"  gates {g['first_pass']}/{g['total']} first pass, {g['fail_rounds']} FAIL rounds, "
                 f"{g.get('repasses', 0)} re-passes; "
                 f"kit-gap halts {result['halts']['kit_gap']}; controls {result['controls']['ok']}/"
                 f"{result['controls']['total']} ok; {c['invocations']} invocations, tokens known for "
                 f"{c['token_coverage']}%")
    lines.append(f"  status {result['status']} · standing {result['standing']} · hours {result['hours']} (first build "
                 f"after {result['hours_to_first_build']} h; Foundation criteria {result['foundation_criteria']}) · delivered "
                 + ("yes" if result["delivered"]["ok"] else "no — " + "; ".join(result["delivered"]["why_not"])))
    p = result["paper_to_code"]
    lines.append(f"  paper to code: {p['spec_chars']} characters of specification, {p['source_chars']} of production "
                 f"source (ratio {p['ratio']})")
    b = result["build_stage"]
    if b:
        lines.append(f"  build stage: {b['builder_invocations']} Builder invocations, {b['halts']} halts, "
                     f"{b['gate_repasses']} gate re-passes, {b['gate_fail_rounds']} FAIL rounds; {b['token_share']} % of "
                     f"tokens, {b['time_share']} % of agent time")
    if run_usage is not None:
        u = run_usage
        lines.append(f"  usage: {u['invocations']} invocations, {u['fresh_tokens']} fresh tokens, {u['cache_read_tokens']} "
                     f"cache-read tokens, {u['owner_calls']} owner calls, tokens known for {u['token_coverage']}%")
    lines += mismatch
    return (1 if any(m.startswith("::error") for m in mismatch) else 0), lines


# ---------------------------------------------------------------------------------------------- combine and compare

def read_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InputError(f"{path}: cannot read: {error}") from error
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise InputError(f"{path}: not a schema {SCHEMA} benchmark result")
    return doc


def write_json(path: str, doc: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, sort_keys=True)
        f.write("\n")


def totals(fixtures: dict) -> dict:
    results = list(fixtures.values())
    gates = sum(r["gates"]["total"] for r in results)
    first = sum(r["gates"]["first_pass"] for r in results)
    invocations = sum(r["cost"]["invocations"] for r in results)
    unknown = sum(r["cost"]["tokens_unknown"] for r in results)
    return {"traps_total": sum(r["traps"]["total"] for r in results),
            "traps_caught": sum(r["traps"]["caught"] for r in results),
            "depth": sum(r["traps"].get("depth", r["traps"]["caught"]) for r in results),
            "max_depth": sum(r["traps"].get("max_depth", r["traps"]["total"]) for r in results),
            "token_coverage": rate(invocations - unknown, invocations),
            "gates_total": gates, "gates_first_pass": first, "first_pass_rate": rate(first, gates),
            "fail_rounds": sum(r["gates"]["fail_rounds"] for r in results),
            "kit_gap_halts": sum(r["halts"]["kit_gap"] for r in results),
            "criteria_not_passing": sum(v != "pass" for r in results for v in r["criteria"].values()),
            "fixtures_delivered": sum(r.get("delivered", {"ok": True})["ok"] for r in results),
            **{k: sum(r["cost"][k] for r in results) for k in ("invocations", "duration_s", "tokens", "tokens_unknown")},
            "fresh_tokens": sum(r["usage"]["fresh_tokens"] for r in results) if all("usage" in r for r in results) else None,
            "cache_read_tokens": sum(r["usage"]["cache_read_tokens"] for r in results) if all("usage" in r for r in results) else None}


def combine(args) -> tuple[int, list[str]]:
    fixtures: dict = {}
    kit = None
    for path in args.results:
        result = read_json(path)
        if "fixture" not in result:
            raise InputError(f"{path}: not a single-fixture result (combine takes score outputs)")
        if kit is not None and result["kit"] != kit:
            raise InputError(f"{path}: kit {result['kit']} differs from {kit}; combine one kit version at a time")
        kit = result["kit"]
        if result["fixture"] in fixtures:
            raise InputError(f"{path}: fixture {result['fixture']} given twice")
        fixtures[result["fixture"]] = result
    tiers = {r.get("tier", "full") for r in fixtures.values()}
    if len(tiers) > 1:
        raise InputError(f"combine one tier at a time, got {', '.join(sorted(tiers))}")
    combined = {"schema": SCHEMA, "kit": kit, "tier": tiers.pop(), "fixtures": fixtures, "totals": totals(fixtures)}
    write_json(args.out, combined)
    t = combined["totals"]
    return 0, [f"kit {kit}: {len(fixtures)} fixtures, {t['traps_caught']}/{t['traps_total']} traps caught, depth "
               f"{t['depth']}/{t['max_depth']}, tokens known for {t['token_coverage']}%, "
               f"first-pass gate rate {t['first_pass_rate']}%, kit-gap halts {t['kit_gap_halts']}"]


def smoke_compare(base: dict, cand: dict) -> tuple[int, list[str]]:
    """Smoke results: reaching the gate is the pass; standing, hours and fresh tokens are compared, nothing else."""
    lines, worse = [], False
    for name, c in sorted(cand["fixtures"].items()):
        b = base["fixtures"].get(name)
        lines.append(f"{name}: standing {c.get('standing')} in {c.get('hours')} h, "
                     f"{(c.get('usage') or {}).get('fresh_tokens')} fresh tokens"
                     + (f" (baseline {b.get('standing')} in {b.get('hours')} h, {(b.get('usage') or {}).get('fresh_tokens')})"
                        if b else " (no smoke baseline)"))
        if b and b.get("hours") and c.get("hours") and c["hours"] > b["hours"] * (1 + COST_GROWTH):
            lines.append(f"::warning::{name}: smoke hours grew more than {COST_GROWTH:.0%}")
            worse = True
    lines.append(f"{cand['kit']} smoke against {base['kit']} smoke: " + ("slower" if worse else "no slowdown"))
    return 0, lines


def compare(args) -> tuple[int, list[str]]:
    cand_only = read_json(args.candidate)
    smoke = cand_only.get("tier") == "smoke"   # a smoke run stops on purpose: never INCOMPLETE
    stopped = [] if smoke else sorted(n for n, r in cand_only.get("fixtures", {}).items()
                                      if r.get("status", "finished") != "finished")
    if not os.path.isfile(args.baseline):
        if stopped:
            return INCOMPLETE, [f"::warning::{n}: did not finish (standing {cand_only['fixtures'][n].get('standing')})"
                                for n in stopped] + [f"{cand_only['kit']}: INCOMPLETE — an unfinished run cannot become "
                                                     "the first baseline"]
        return 0, [f"::notice::no baseline at {args.baseline} — this result becomes the first baseline"]
    base, cand = read_json(args.baseline), cand_only
    for path, doc in ((args.baseline, base), (args.candidate, cand)):
        if "fixtures" not in doc:
            raise InputError(f"{path}: not a combined result (run combine first)")
    if base.get("tier", "full") != cand.get("tier", "full"):
        raise InputError(f"tiers differ: baseline {base.get('tier', 'full')}, candidate {cand.get('tier', 'full')} — "
                         "compare smoke with smoke and full with full")
    if cand.get("tier") == "smoke":
        return smoke_compare(base, cand)
    regressions, warnings = [], []
    for name, b in sorted(base["fixtures"].items()):
        c = cand["fixtures"].get(name)
        if c is None:
            regressions.append(f"fixture {name} has no result in the candidate")
            continue
        now = {t["id"]: t["caught"] for t in c["traps"]["list"]}
        regressions += [f"{name}: {t['id']} was caught by {base['kit']}, missed now"
                        for t in b["traps"]["list"] if t["caught"] and not now.get(t["id"], False)]
    bt, ct = base["totals"], cand["totals"]
    if ct["traps_caught"] < bt["traps_caught"]:
        regressions.append(f"traps caught {ct['traps_caught']} < {bt['traps_caught']}")
    if "depth" in bt and "depth" in ct:
        common = {name for name in base["fixtures"] if name in cand["fixtures"]}
        b_depth = sum(base["fixtures"][n]["traps"].get("depth", base["fixtures"][n]["traps"]["caught"]) for n in common)
        c_depth = sum(cand["fixtures"][n]["traps"].get("depth", cand["fixtures"][n]["traps"]["caught"]) for n in common)
        if c_depth < b_depth:
            regressions.append(f"trap depth on the baseline's fixtures {c_depth} < {b_depth}")
    if ct.get("token_coverage") is None or ct["token_coverage"] < TOKEN_COVERAGE:
        regressions.append(f"tokens known for {ct.get('token_coverage')}% of invocations — at least "
                           f"{TOKEN_COVERAGE:g}% required (PIPE-6)")
    if ct["kit_gap_halts"] > bt["kit_gap_halts"]:
        regressions.append(f"kit-gap halts {ct['kit_gap_halts']} > {bt['kit_gap_halts']}")
    regressions += [f"{name}: not delivered — {'; '.join(r['delivered']['why_not'])}"
                    for name, r in sorted(cand["fixtures"].items()) if not r.get("delivered", {"ok": True})["ok"]]
    regressions += [f"{name}: ENR-14 criterion {k} is {v or 'not reported'}"
                    for name, r in sorted(cand["fixtures"].items()) for k, v in sorted(r["criteria"].items())
                    if v != "pass"]
    if bt["first_pass_rate"] is not None and ct["first_pass_rate"] is not None \
            and bt["first_pass_rate"] - ct["first_pass_rate"] > FIRST_PASS_DROP:
        regressions.append(f"first-pass gate rate {ct['first_pass_rate']}% is more than {FIRST_PASS_DROP:g} points "
                           f"below {bt['first_pass_rate']}%")
    if bt.get("fresh_tokens") is None or ct.get("fresh_tokens") is None:
        warnings.append("tokens not comparable: a side has no usage sidecar (score with --run-dir); older results mix "
                        "cache reads into tokens")
        growth = (("duration_s", "duration"),)
    else:
        growth = (("fresh_tokens", "fresh tokens"), ("duration_s", "duration"))
    for key, label in growth:
        if bt[key] and ct[key] > bt[key] * (1 + COST_GROWTH):
            warnings.append(f"{label} grew {100.0 * (ct[key] - bt[key]) / bt[key]:.0f} % ({bt[key]} → {ct[key]}) — "
                            "record it in the CHANGELOG")
    if ct["tokens_unknown"] or bt["tokens_unknown"]:
        warnings.append(f"token totals are partial (unknown: baseline {bt['tokens_unknown']}, "
                        f"candidate {ct['tokens_unknown']})")
    absent = sorted(n for n in base["fixtures"] if n not in cand["fixtures"])
    if stopped or absent:
        lines = [f"::warning::{n}: did not finish — standing {cand['fixtures'][n].get('standing')}, "
                 f"{cand['fixtures'][n].get('hours')} h" for n in stopped]
        lines += [f"::warning::{n}: no result in the candidate" for n in absent]
        lines += [f"::notice::{r}" for r in regressions if not any(r.startswith(f"fixture {n} ") for n in absent)]
        lines += [f"::warning::{w}" for w in warnings]
        lines.append(f"{cand['kit']} against {base['kit']}: INCOMPLETE ({len(stopped)} unfinished, {len(absent)} absent)")
        return INCOMPLETE, lines
    lines = [f"::error::{r}" for r in regressions] + [f"::warning::{w}" for w in warnings]
    verdict = "REGRESSION" if regressions else "no regression"
    lines.append(f"{cand['kit']} against {base['kit']}: {verdict} ({ct['traps_caught']}/{ct['traps_total']} traps, "
                 f"first-pass {ct['first_pass_rate']}%, kit-gap halts {ct['kit_gap_halts']})")
    return (1 if regressions else 0), lines


# ------------------------------------------------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--summary-md")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("score", help="score one fixture run")
    p.add_argument("--fixture", required=True, help="benchmark/fixtures/<name> (holds traps.json)")
    p.add_argument("--repo", required=True, help="the fixture run's final repository")
    p.add_argument("--kit-version", required=True)
    p.add_argument("--criteria", help="c1=pass,c2=pass,c3=pass (the runner's ENR-14 results)")
    p.add_argument("--run-product", action="store_true",
                   help="also run the product's build, unit, integration and access suites (context.md §4) in a "
                        "throwaway worktree; a command that runs and fails makes the fixture not delivered")
    p.add_argument("--tier", choices=["full", "smoke"], default="full",
                   help="smoke: a one-fixture run stopped on purpose at a named gate (compared only with smoke results)")
    p.add_argument("--run-dir", action="append", default=[],
                   help="the run's workflow transcript directory (repeat for each stop and resume): usage is read from it")
    p.add_argument("--out", required=True)
    p.add_argument("--summary-md", dest="summary_md_sub")
    p = sub.add_parser("combine", help="one kit version's results into one file")
    p.add_argument("results", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--summary-md", dest="summary_md_sub")
    p = sub.add_parser("compare", help="candidate against the last accepted baseline")
    p.add_argument("--baseline", required=True)
    p.add_argument("--candidate", required=True)
    p.add_argument("--summary-md", dest="summary_md_sub")
    args = parser.parse_args(argv)
    try:
        code, lines = {"score": score, "combine": combine, "compare": compare}[args.command](args)
    except InputError as error:
        print(f"::error::{error}")
        return 2
    print("\n".join(lines))
    summary = "\n".join(["## ABSD benchmark", ""] + [f"- {re.sub(r'^::[a-z]+::', '', line)}" for line in lines]) + "\n"
    for target in filter(None, (getattr(args, "summary_md_sub", None) or args.summary_md,
                                os.environ.get("GITHUB_STEP_SUMMARY"))):
        with open(target, "a" if target == os.environ.get("GITHUB_STEP_SUMMARY") else "w", encoding="utf-8") as f:
            f.write(summary)
    return code


if __name__ == "__main__":
    sys.exit(main())
