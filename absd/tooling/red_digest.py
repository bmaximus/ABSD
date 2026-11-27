#!/usr/bin/env python3
"""A short digest of a test run from its JUnit XML reports, instead of raw runner output (ABSD playbook TRACE-6).

The Tester's red evidence (Plan & Bind, Reproduce) and the Builder's work-package runs read this digest, not
thousands of lines of runner output: counts, then one line per TC id with its state and the first line of its failure
message. The raw reports stay in the evidence folder for the Auditor.

usage:
  red_digest.py --junit 'reports/**/*.xml' [--junit ...] [--expect red|green] [--out digest.md]
    --expect red    (Plan & Bind) list every TC that passed — a test bound before its code should fail
    --expect green  (Verify, a work package) list every TC that did not pass
Exit codes: 0 digest written (an unexpected state is listed, not an error), 2 no report or an unreadable one.
Standard library only.
"""
from __future__ import annotations

import argparse
import glob
import re
import sys
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
TC = re.compile(r"\bTC-\d{4,}\b")
MAX_MESSAGE = 140


def cases(patterns: list[str]) -> list[dict]:
    paths = sorted({p for pattern in patterns for p in glob.glob(pattern, recursive=True)})
    if not paths:
        raise FileNotFoundError(f"no JUnit report matches {', '.join(patterns)}")
    out = []
    for path in paths:
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as error:
            raise ValueError(f"{path}: {error}") from error
        for case in root.iter("testcase"):
            name, classname = case.get("name", ""), case.get("classname", "")
            bad = case.find("failure") if case.find("failure") is not None else case.find("error")
            state = "skipped" if case.find("skipped") is not None else "red" if bad is not None else "green"
            message = ""
            if bad is not None:
                message = (bad.get("message") or (bad.text or "")).strip().splitlines()[0:1]
                message = message[0][:MAX_MESSAGE] if message else ""
            props = " ".join(p.get("value", "") for p in case.iter("property"))
            ids = sorted(set(TC.findall(f"{name} {classname} {props}"))) or ["(no TC id)"]
            out.append({"ids": ids, "title": f"{classname} › {name}" if classname else name, "state": state,
                        "message": message})
    return out


def digest(found: list[dict], expect: str | None) -> str:
    counts = {s: sum(c["state"] == s for c in found) for s in ("red", "green", "skipped")}
    lines = [f"Run digest: {len(found)} tests — red {counts['red']} · green {counts['green']} · skipped {counts['skipped']}",
             ""]
    if expect:
        wrong = [c for c in found if (c["state"] != "red" if expect == "red" else c["state"] != "green")]
        lines.append(f"Expected {expect}: {len(wrong)} not {expect}" + (":" if wrong else ""))
        lines += [f"- {', '.join(c['ids'])} {c['state'].upper()} — {c['title']}" for c in wrong]
        lines.append("")
    lines.append("| TC | State | Test | First line of the failure |")
    lines.append("|---|---|---|---|")
    for c in sorted(found, key=lambda c: (c["ids"], c["title"])):
        lines.append(f"| {', '.join(c['ids'])} | {c['state']} | {c['title']} | {c['message'].replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--junit", action="append", required=True)
    parser.add_argument("--expect", choices=["red", "green"])
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    try:
        text = digest(cases(args.junit), args.expect)
    except (OSError, ValueError) as error:
        print(f"::error::{error}")
        return 2
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
