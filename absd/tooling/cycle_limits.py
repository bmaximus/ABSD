#!/usr/bin/env python3
"""Hard cycle limits (ABSD:PIPE-10): refuse a gate round or a Builder resume that the limits do not allow.

The Manager runs `check` before it starts a gate's review round or resumes a halted Builder, and stops on exit 1;
a dispatching harness (ABSD:PIPE-8) may run it too. Prose limits are read and argued with; this tool is not.

It reads absd-project/working/cycle.md:
  Gate ledger   one row per gate verdict. The Gate cell names the gate (G1, GUX, G2, G2R, GT, DQA or "Design QA",
                G3; "Gate 2R", "Gate T", "Gate UX", "Gate 1" … also read) and, for every round of a slice — its G2
                included — the slice (G2·S2, G2R·S2, GT S3, G2R-S2b). The Verdict cell holding FAIL counts one round,
                a re-pass row's FAIL included (a re-pass that passes counts nothing — RULES §2).
                G2 and G2R share one counter (G2·2R). A row whose Gate cell reads "CR-n reset" (a Mode C re-entry at
                the analysis) clears every gate counter above it; the cycle total keeps counting. Any other Gate
                cell naming no gate is an error (exit 2): an unreadable ledger is never counted as zero.
  Route         a row whose Agent · mode cell starts with "owner" (the Manager's question batch to the user) and whose
                Gate cell names a gate counts one owner batch for that gate and slice.
  Invocation log  a Builder row whose Reply status holds HALTED counts one halt; a Builder Build or Fix row (not a
                Resume) counts one pass of the slice it names in its Mode or Brief cell (S2) — none: the cycle. An
                Analyst or Designer row whose Mode says delta or apply, logged after the first row of a later stage
                (Designer, Architect, Tester, Builder, Auditor), counts one re-entry of that artifact. Architect rows
                between a Builder HALTED row and the next Builder row are that halt's blueprint repairs.

Limits: 3 FAIL rounds per gate counter and slice (a split slice gets new ids, S2a and S2b, with fresh counters
— the split itself is the convergence step, ABSD:ARCH-27) · 3 Builder passes per slice · 3 halts per cycle · 8 FAIL
rounds per cycle in total · 6 re-entries per artifact (analysis, design) per cycle — G1 and GUX are refused past it ·
2 Architect repairs per Builder halt (`--next halt-delta`): a gap two repairs did not close is split or deferred ·
2 owner question batches per gate and slice (`--next ask --gate G1 [--slice Sn]`): past it, take the defaults or park.
A limit reached is never extended by another round of the same scope: the options are split (a slice), defer (to a
later cycle), the user's written risk acceptance, or park (Mode P).

Usage:
  cycle_limits.py check --cycle <cycle.md> --next <G1|GUX|G2|G2R|GT|DQA|build|build-pass|analyst-delta|designer-delta>
                  [--slice S2]
    build: resume a halted Builder (the halt limit) · build-pass: start a new Build or Fix pass (the pass limit) ·
    analyst-delta, designer-delta: re-enter the analysis or the design after a later stage started (re-entry limit) ·
    halt-delta: another Architect repair of the blueprint gap the last Builder halt named (2 per halt) ·
    ask: another question batch to the owner for --gate (2 per gate and slice)
  cycle_limits.py status --cycle <cycle.md>
Exit codes: 0 allowed (status: printed), 1 refused, 2 unreadable input.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

ROUND_LIMIT = 3
HALT_LIMIT = 3
PASS_LIMIT = 3
CYCLE_BUDGET = 8
REENTRY_LIMIT = 6
HALT_REPAIR_LIMIT = 2
ASK_LIMIT = 2
STAGES = ("analyst", "designer", "architect", "tester", "builder", "auditor")
DELTA = re.compile(r"\b(delta|apply)\b", re.IGNORECASE)
COUNTER = {"G1": "G1", "GUX": "GUX", "G2": "G2·2R", "G2R": "G2·2R", "GT": "GT", "DQA": "DQA", "G3": "G3"}
GATE = re.compile(r"\b(G2R|G2|G1|GUX|GT|G3|DQA|Design QA|Gate 2R|Gate 2|Gate 1|Gate UX|Gate T|Gate 3|2R)\b", re.IGNORECASE)
LONG = {"GATE 2R": "G2R", "2R": "G2R", "GATE 2": "G2", "GATE 1": "G1", "GATE UX": "GUX", "GATE T": "GT", "GATE 3": "G3",
        "DESIGN QA": "DQA"}
RESET = re.compile(r"\bCR-\d+\s+reset\b", re.IGNORECASE)
RESUME = re.compile(r"\bresume", re.IGNORECASE)
SLICE = re.compile(r"(?<![A-Za-z0-9])S\d+[a-z]*(?![A-Za-z0-9])")
FAIL = re.compile(r"\bFAIL\b")
HALTED = re.compile(r"\bHALTED\b")
OPTIONS = ("split the slice into smaller slices (ABSD:ARCH-27), defer it to a later cycle, the user's written risk "
           "acceptance, or park (Mode P); another round of the same scope is not an option (ABSD:PIPE-10)")


class InputError(Exception):
    pass


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def section_rows(text: str, heading: str) -> tuple[list[str], list[list[str]]]:
    """(lower-cased header, data rows) of the first table under the first '## <heading>' section."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if re.match(r"^##\s+" + re.escape(heading), line, re.IGNORECASE)), None)
    if start is None:
        raise InputError(f"no '## {heading}' section in cycle.md")
    header: list[str] = []
    rows: list[list[str]] = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if not line.lstrip().startswith("|"):
            if header:
                break
            continue
        row = cells(line)
        if not header:
            header = [cell.lower() for cell in row]
        elif all(re.fullmatch(r":?-+:?", cell) for cell in row if cell):
            continue
        else:
            rows.append(row)
    return header, rows


def column(header: list[str], word: str, default: int) -> int:
    return next((i for i, name in enumerate(header) if name.startswith(word)), default)


def key_of(gate_cell: str) -> tuple[str, str] | None:
    match = GATE.search(gate_cell)
    if not match:
        return None
    name = match.group(1).upper()
    name = LONG.get(name, name)
    sliced = SLICE.search(gate_cell[match.end():]) or SLICE.search(gate_cell)
    return COUNTER[name], sliced.group(0) if sliced else ""


def counts(text: str) -> tuple[dict, int, int, dict, dict]:
    """({(counter, slice): FAIL rounds}, FAIL rounds in total, Builder halts, {slice: Builder passes},
    {analyst|designer: re-entries})."""
    header, rows = section_rows(text, "Gate ledger")
    gate_col, round_col, verdict_col = column(header, "gate", 0), column(header, "round", 1), column(header, "verdict", 2)
    rounds: dict = {}
    total = 0
    for row in rows:
        gate_cell = row[gate_col] if gate_col < len(row) else ""
        if RESET.search(gate_cell):
            rounds = {}
            continue
        if not any(cell.strip() for cell in row):
            continue
        key = key_of(gate_cell)
        if key is None:
            raise InputError(f"Gate ledger row names no gate: '{gate_cell}' (write G1, GUX, G2, G2R, GT, DQA or G3, "
                             "with ·Sn for a slice round)")
        if verdict_col < len(row) and FAIL.search(row[verdict_col]):   # a re-pass row's FAIL counts too
            rounds[key] = rounds.get(key, 0) + 1
            total += 1
    halts = 0
    passes: dict = {}
    reentries = {"analyst": 0, "designer": 0}
    seen: set = set()
    repairs = None          # Architect rows since the last Builder halt; None when no halt is open
    try:
        header, rows = section_rows(text, "Invocation log")
    except InputError:
        rows = []
    agent_col, mode_col = column(header, "agent", 2), column(header, "mode", 3)
    brief_col, status_col = column(header, "brief", 4), column(header, "reply", 5)
    for row in rows:
        cell = lambda i: row[i] if i < len(row) else ""   # noqa: E731
        agent = next((a for a in STAGES if a in cell(agent_col).lower()), "")
        if agent in reentries and DELTA.search(cell(mode_col)) \
                and any(STAGES.index(a) > STAGES.index(agent) for a in seen):
            reentries[agent] += 1
        if agent:
            seen.add(agent)
        if agent == "architect" and repairs is not None:
            repairs += 1
        if agent != "builder":
            continue
        repairs = 0 if HALTED.search(cell(status_col)) else None
        if HALTED.search(cell(status_col)):
            halts += 1
        mode = cell(mode_col)
        if re.search(r"\b(build|fix)\b", mode, re.IGNORECASE) and not RESUME.search(mode):
            sliced = SLICE.search(mode) or SLICE.search(cell(brief_col))
            name = sliced.group(0) if sliced else ""
            passes[name] = passes.get(name, 0) + 1
    reentries["halt_repairs"] = repairs if repairs is not None else 0
    return rounds, total, halts, passes, reentries


def label(key: tuple[str, str]) -> str:
    return key[0] + (f"·{key[1]}" if key[1] else "")


def owner_batches(text: str) -> dict:
    """{(counter, slice): owner question batches} from Route rows whose Agent · mode starts with "owner"."""
    try:
        header, rows = section_rows(text, "Route")
    except InputError:
        return {}
    agent_col, gate_col = column(header, "agent", 1), column(header, "gate", 2)
    batches: dict = {}
    for row in rows:
        agent = row[agent_col] if agent_col < len(row) else ""
        if not re.match(r"^[\W_]*owner\b", agent, re.IGNORECASE):
            continue
        key = key_of(row[gate_col] if gate_col < len(row) else "")
        if key:
            batches[key] = batches.get(key, 0) + 1
    return batches


def check_ask(text: str, gate: str, slice_id: str) -> tuple[bool, str]:
    key = (COUNTER[gate], slice_id)
    used = owner_batches(text).get(key, 0)
    if used >= ASK_LIMIT:
        return False, (f"REFUSED ask {label(key)}: {used}/{ASK_LIMIT} owner question batches — take the recommended "
                       "defaults (operability) as listed assumptions, defer the product question to a later cycle, "
                       "or park; never a third batch for the same gate (ABSD:ELIC-19)")
    return True, f"ALLOWED ask {label(key)}: batch {used + 1} of {ASK_LIMIT}"


def check(text: str, step: str, slice_id: str) -> tuple[bool, str]:
    rounds, total, halts, passes, reentries = counts(text)
    artifact = {"analyst-delta": "analyst", "designer-delta": "designer", "G1": "analyst", "GUX": "designer"}.get(step)
    if artifact and reentries[artifact] >= REENTRY_LIMIT + (step in ("G1", "GUX")):
        # a delta past the limit is refused; its gate is refused once a delta beyond the limit was run anyway
        what = "analysis" if artifact == "analyst" else "design"
        return False, (f"REFUSED {step}: the {what} was re-entered {reentries[artifact]} times after a later stage "
                       f"started (limit {REENTRY_LIMIT}) — batch the open points into one delta with one sign-off, "
                       "defer the requirement to a later cycle, the user's written risk acceptance, or park")
    if step == "halt-delta":
        used = reentries["halt_repairs"]
        if used >= HALT_REPAIR_LIMIT:
            return False, (f"REFUSED halt-delta: {used}/{HALT_REPAIR_LIMIT} Architect repairs since the last Builder halt "
                           "did not let the Builder resume — split the slice, defer the work package, the user's "
                           "written risk acceptance, or park")
        return True, f"ALLOWED halt-delta: repair {used + 1} of {HALT_REPAIR_LIMIT} for the open halt"
    if step in ("analyst-delta", "designer-delta"):
        return True, f"ALLOWED {step}: {reentries[artifact]}/{REENTRY_LIMIT} re-entries"
    if step == "build-pass":
        used = passes.get(slice_id, 0)
        where = f"slice {slice_id}" if slice_id else "the cycle"
        if used >= PASS_LIMIT:
            return False, f"REFUSED Builder pass {used + 1} of {where}: {used}/{PASS_LIMIT} passes — options: " + OPTIONS
        return True, f"ALLOWED Builder pass {used + 1} of {where} ({used}/{PASS_LIMIT}) · halts {halts}/{HALT_LIMIT}"
    if step == "build":
        if halts >= HALT_LIMIT:
            return False, f"REFUSED Builder resume: halts {halts}/{HALT_LIMIT} — escalate to the user; options: " + OPTIONS
        return True, f"ALLOWED Builder resume: halts {halts}/{HALT_LIMIT}"
    key = (COUNTER[step], slice_id)
    used = rounds.get(key, 0)
    if used >= ROUND_LIMIT:
        return False, f"REFUSED {label(key)} round {used + 1}: {used}/{ROUND_LIMIT} FAIL rounds — options: " + OPTIONS
    if total >= CYCLE_BUDGET:
        return False, (f"REFUSED {label(key)}: the cycle spent its {CYCLE_BUDGET} FAIL rounds — cut scope (defer slices "
                       "to a later cycle) or park; options: " + OPTIONS)
    return True, (f"ALLOWED {label(key)} round {used + 1} ({used}/{ROUND_LIMIT} FAIL rounds) · cycle FAIL rounds "
                  f"{total}/{CYCLE_BUDGET} · halts {halts}/{HALT_LIMIT}")


def status(text: str) -> str:
    rounds, total, halts, passes, reentries = counts(text)
    parts = [f"{label(key)} {n}/{ROUND_LIMIT}" for key, n in sorted(rounds.items())] or ["no FAIL round"]
    parts += [f"{a} re-entries {n}/{REENTRY_LIMIT}" for a, n in sorted(reentries.items()) if n and a != "halt_repairs"]
    if reentries["halt_repairs"]:
        parts.append(f"repairs of the open halt {reentries['halt_repairs']}/{HALT_REPAIR_LIMIT}")
    parts += [f"Builder passes{' ' + name if name else ''} {n}/{PASS_LIMIT}" for name, n in sorted(passes.items())]
    return " · ".join(parts) + f" · cycle FAIL rounds {total}/{CYCLE_BUDGET} · halts {halts}/{HALT_LIMIT}"


def read_cycle(path: str) -> str:
    """cycle.md, with the Gate ledger and Invocation log rows that cycle_log.py moved to cycle_log.md put back in front
    (older first), so a compacted cycle counts the same (ABSD:PIPE-11)."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    log_path = os.path.join(os.path.dirname(path), "cycle_log.md")
    if not os.path.isfile(log_path):
        return text
    with open(log_path, encoding="utf-8") as f:
        log_text = f.read()
    for heading in ("Gate ledger", "Invocation log"):
        try:
            _, old = section_rows(log_text, heading)
            header, rows = section_rows(text, heading)
        except InputError:
            continue
        if not old:
            continue
        table = "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                          + ["| " + " | ".join(r) + " |" for r in old + rows])
        text = re.sub(r"(?ms)^(## " + re.escape(heading) + r"[^\n]*\n)(.*?)(?=^## |\Z)",
                      lambda m: m.group(1) + table + "\n\n", text, count=1)
    return text


def status_of(path: str) -> str:
    return status(read_cycle(path))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("check", help="may this gate round or Builder resume start?")
    run.add_argument("--cycle", default="absd-project/working/cycle.md")
    run.add_argument("--next", required=True, choices=["G1", "GUX", "G2", "G2R", "GT", "DQA", "build", "build-pass",
                                                   "analyst-delta", "designer-delta", "halt-delta", "ask"])
    run.add_argument("--gate", choices=["G1", "GUX", "G2", "G2R", "GT", "DQA"], help="ask: the gate the batch serves")
    run.add_argument("--slice", default="", help="the slice the round reviews (S2, S2a); omit for a whole-cycle gate")
    show = commands.add_parser("status", help="print every counter")
    show.add_argument("--cycle", default="absd-project/working/cycle.md")
    args = parser.parse_args(argv)
    try:
        text = read_cycle(args.cycle)
        if args.command == "status":
            print(status(text))
            return 0
        if args.slice and not SLICE.fullmatch(args.slice):
            raise InputError(f"--slice {args.slice}: expected S<n>, optionally with a letter (S2, S2a)")
        if args.next == "ask":
            if not args.gate:
                raise InputError("--next ask needs --gate")
            allowed, message = check_ask(text, args.gate, args.slice)
        else:
            allowed, message = check(text, args.next, args.slice)
    except (OSError, InputError) as error:
        print(f"::error::{error}")
        return 2
    print(message)
    return 0 if allowed else 1


if __name__ == "__main__":
    sys.exit(main())
