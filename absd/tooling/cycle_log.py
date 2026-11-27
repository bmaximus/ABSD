#!/usr/bin/env python3
"""Keep cycle.md current state only (ABSD playbook PIPE-11): history moves to cycle_log.md; the Manager starts from status.

The Manager owns both files: absd-project/working/cycle.md (what is true now) and absd-project/working/cycle_log.md
(what happened; archived with the cycle). This tool moves closed history out of cycle.md, prints the state the Manager
starts each turn from, and fails when cycle.md grows past its limits.

  compact  moves into cycle_log.md, under the same "## <section>" heading and table header (appended, oldest first):
             Route           rows whose Status starts with done or skipped, except the last 3
             Gate ledger     every row except the last 3 (cycle_limits.py counts both files)
             Invocation log  rows with a reply status, except the last 3
             Pending routes  rows whose Status starts with closed, answered, done, resolved, withdrawn or fixed
             Decisions       bullet lines except the last 5
           Idempotent; run it after logging every reply, then commit both files.
  status   prints the Resume point, the counters (cycle_limits.py status), the open Pending routes and the last Route
           rows — the Manager reads this, not the whole cycle.md, at the start of every turn.
  check    exit 1 when cycle.md is over 30,000 characters or one of its table rows is over 600 characters (write the
           detail in the artifact or the brief and cite it); exit 0 otherwise.

usage: cycle_log.py <compact|status|check> [--cycle absd-project/working/cycle.md] [--log <dir of cycle>/cycle_log.md]
Exit codes: 0 ok, 1 check failed, 2 unreadable input. Standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.dont_write_bytecode = True
MAX_CHARS = 30000
MAX_ROW = 600
KEEP = {"Route": 3, "Gate ledger": 3, "Invocation log": 3, "Decisions": 5}
DONE = re.compile(r"^[\W_]*(?:done|skipped)\b", re.IGNORECASE)
CLOSED = re.compile(r"^[\W_]*(?:closed|answered|done|resolved|withdrawn|fixed)\b", re.IGNORECASE)
LOG_HEAD = "# Cycle log — history moved out of cycle.md by absd/tooling/cycle_log.py (archived with the cycle)\n"


class InputError(Exception):
    pass


def sections(text: str) -> list[list[str]]:
    """[[heading line, body lines…], …]; the part before the first '## ' heading is section 0 with heading ''."""
    out: list[list[str]] = [[""]]
    for line in text.split("\n"):
        if line.startswith("## "):
            out.append([line])
        else:
            out[-1].append(line)
    return out


def name_of(heading: str) -> str:
    return re.sub(r"\s*\(.*$", "", heading[3:]).strip() if heading else ""


def cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def table(body: list[str]) -> tuple[int, int, int]:
    """(header index, first data row index, end index) of the first table in a section body; (-1, -1, -1) if none."""
    start = next((i for i, l in enumerate(body) if l.lstrip().startswith("|")), -1)
    if start < 0:
        return -1, -1, -1
    end = start
    while end < len(body) and body[end].lstrip().startswith("|"):
        end += 1
    first = start + 2 if end - start >= 2 and re.fullmatch(r"[\s|:-]+", body[start + 1]) else start + 1
    return start, first, end


def status_col(header: str, word: str) -> int:
    names = [c.lower() for c in cells(header)]
    return next((i for i, n in enumerate(names) if n.startswith(word)), len(names) - 1)


def moved_rows(name: str, body: list[str]) -> tuple[list[str], list[int], str]:
    """(header + separator lines, indexes of body lines to move, kind) for one section."""
    if name == "Decisions":
        bullets = [i for i, l in enumerate(body) if l.startswith("- ")]
        cut = bullets[:-KEEP["Decisions"]] if len(bullets) > KEEP["Decisions"] else []
        moved: list[int] = []
        for i in cut:                       # a bullet and its indented continuation lines
            moved.append(i)
            j = i + 1
            while j < len(body) and body[j].startswith("  ") and not body[j].startswith("- "):
                moved.append(j)
                j += 1
        return [], moved, "bullets"
    start, first, end = table(body)
    if start < 0:
        return [], [], "table"
    rows = list(range(first, end))
    header = body[start]
    if name == "Route":
        col = status_col(header, "status")
        candidates = [i for i in rows if DONE.search(cells(body[i])[col] if col < len(cells(body[i])) else "")]
        keep = set(rows[-KEEP["Route"]:])
        rows = [i for i in candidates if i not in keep]
    elif name == "Gate ledger":
        rows = rows[:-KEEP["Gate ledger"]] if len(rows) > KEEP["Gate ledger"] else []
    elif name == "Invocation log":
        col = status_col(header, "reply")
        answered = [i for i in rows if (cells(body[i])[col] if col < len(cells(body[i])) else "").strip()]
        keep = set(rows[-KEEP["Invocation log"]:])
        rows = [i for i in answered if i not in keep]
    elif name == "Pending routes":
        col = status_col(header, "status")
        rows = [i for i in rows if CLOSED.search(cells(body[i])[col] if col < len(cells(body[i])) else "")]
    else:
        rows = []
    return body[start:first], rows, "table"


def compact(cycle_text: str, log_text: str) -> tuple[str, str, int]:
    parts = sections(cycle_text)
    log_parts = sections(log_text if log_text.strip() else LOG_HEAD)
    by_name = {name_of(p[0]): p for p in log_parts}
    total = 0
    for part in parts[1:]:
        name = name_of(part[0])
        if name not in ("Route", "Gate ledger", "Invocation log", "Pending routes", "Decisions"):
            continue
        body = part[1:]
        head, idx, kind = moved_rows(name, body)
        if not idx:
            continue
        lines = [body[i] for i in idx]
        target = by_name.get(name)
        if target is None:
            target = [f"## {name}", ""] + (head if kind == "table" else [])
            log_parts.append(target)
            by_name[name] = target
        while target and target[-1] == "":
            target.pop()
        target.extend(lines)
        target.append("")
        drop = set(idx)
        part[1:] = [l for i, l in enumerate(body) if i not in drop]
        total += len(idx)
    join = lambda ps: "\n".join("\n".join(p) if p[0] else "\n".join(p[1:]) for p in ps)   # noqa: E731
    new_log = join(log_parts).rstrip("\n") + "\n"
    return join(parts), new_log, total


def status(cycle_text: str, cycle_path: str) -> str:
    out = []
    parts = {name_of(p[0]): p[1:] for p in sections(cycle_text)[1:]}
    resume = [l for l in parts.get("Resume point", []) if l.strip()]
    out += ["## Resume point", *resume, ""]
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import cycle_limits   # noqa: E402
        out += ["## Counters", cycle_limits.status_of(cycle_path), ""]
    except Exception as error:   # the counters are a convenience here; check runs them for real
        out += ["## Counters", f"(not available: {error})", ""]
    pending = parts.get("Pending routes", [])
    start, first, end = table(pending)
    if start >= 0:
        col = status_col(pending[start], "status")
        open_rows = [pending[i] for i in range(first, end)
                     if not CLOSED.search(cells(pending[i])[col] if col < len(cells(pending[i])) else "")]
        out += ["## Open pending routes", *(pending[start:first] if open_rows else []), *(open_rows or ["none"]), ""]
    route = parts.get("Route", [])
    start, first, end = table(route)
    if start >= 0:
        out += ["## Last route rows", *route[start:first], *route[max(first, end - 5):end]]
    return "\n".join(out).rstrip() + "\n"


def check(cycle_text: str) -> list[str]:
    problems = []
    if len(cycle_text) > MAX_CHARS:
        problems.append(f"cycle.md has {len(cycle_text)} characters, over {MAX_CHARS}: run cycle_log.py compact and "
                        "keep the Resume point to the next step")
    for n, line in enumerate(cycle_text.split("\n"), 1):
        if line.lstrip().startswith("|") and len(line) > MAX_ROW:
            problems.append(f"cycle.md:{n}: a table row of {len(line)} characters, over {MAX_ROW}: put the detail in "
                            "the artifact or the brief and cite it")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["compact", "status", "check"])
    parser.add_argument("--cycle", default="absd-project/working/cycle.md")
    parser.add_argument("--log", help="default: cycle_log.md next to --cycle")
    args = parser.parse_args(argv)
    log_path = args.log or os.path.join(os.path.dirname(args.cycle), "cycle_log.md")
    try:
        with open(args.cycle, encoding="utf-8") as f:
            text = f.read()
    except OSError as error:
        print(f"::error::{error}")
        return 2
    if args.command == "status":
        print(status(text, args.cycle), end="")
        return 0
    if args.command == "check":
        problems = check(text)
        for p in problems:
            print(f"::error::{p}")
        print(f"cycle_log check: {'FAIL' if problems else 'PASS'} — {len(text)} characters")
        return 1 if problems else 0
    log_text = ""
    if os.path.isfile(log_path):
        with open(log_path, encoding="utf-8") as f:
            log_text = f.read()
    new_cycle, new_log, moved = compact(text, log_text)
    if moved:
        with open(args.cycle, "w", encoding="utf-8") as f:
            f.write(new_cycle)
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(new_log)
    print(f"cycle_log compact: {moved} lines moved to {log_path}; cycle.md now {len(new_cycle)} characters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
