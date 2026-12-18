#!/usr/bin/env python3
"""Print the Checklist section of playbook files (RULES §9): what an agent reads first instead of whole files.

Every playbook file opens with "## Checklist". An agent runs this over the files its manual lists and reads the
printed checklists; it opens a rule's full text (`**CODE-n**` in the same file) only when that item applies to the
work in hand. `--rule CODE-n` prints one rule's full text.

usage:
  checklists.py <playbook file or directory> ...        the Checklist section of each file (a directory: every *.md)
  checklists.py --rule ARCH-27 [--root absd/playbook]   one rule's paragraph and its Why / Check / Applies / Provenance
Exit codes: 0 printed, 1 a file has no Checklist section or the rule was not found, 2 unreadable input.
Standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.join(os.path.dirname(HERE), "playbook")


def files_of(paths: list[str]) -> list[str]:
    out = []
    for path in paths:
        if os.path.isdir(path):   # procedures (ENR-17) and design-language profiles (DSN-35) are opened at
            # their step, not read as checklists
            out += sorted(os.path.join(d, f) for d, _, names in os.walk(path) for f in names
                          if f.endswith(".md") and os.path.basename(d) not in ("procedures", "profiles"))
        else:
            out.append(path)
    return out


def checklist(text: str) -> str | None:
    match = re.search(r"(?ms)^## Checklist[^\n]*\n(.*?)(?=^## |\Z)", text)
    return match.group(1).strip() if match else None


def rule(text: str, rule_id: str) -> str | None:
    match = re.search(r"(?ms)^\*\*" + re.escape(rule_id) + r"\*\* —.*?(?=^\*\*[A-Z][A-Z0-9]*-\d+\*\* —|^#{1,3} |\Z)", text)
    return match.group(0).strip() if match else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--rule", help="print one rule's full text, e.g. ARCH-27")
    parser.add_argument("--root", default=DEFAULT_ROOT, help="where --rule searches (default: the kit's playbook)")
    args = parser.parse_args(argv)
    if args.rule:
        for path in files_of([args.root]):
            with open(path, encoding="utf-8") as f:
                found = rule(f.read(), args.rule)
            if found:
                print(f"# {os.path.relpath(path)}\n\n{found}")
                return 0
        print(f"::error::{args.rule} not found under {args.root}")
        return 1
    if not args.paths:
        parser.error("name playbook files or directories, or --rule")
    missing = 0
    for path in files_of(args.paths):
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except OSError as error:
            print(f"::error::{error}")
            return 2
        items = checklist(text)
        if items is None:
            if os.path.basename(path) != "README.md":
                print(f"::error::{path}: no '## Checklist' section")
                missing += 1
            continue
        print(f"## {os.path.relpath(path)}\n{items}\n")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
