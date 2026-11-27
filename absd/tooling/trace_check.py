#!/usr/bin/env python3
"""ID coverage between ABSD pipeline artifacts, so the Manager gates on mechanical checks instead of reading them.

An id is
  DEFINED in a Markdown file when it is the first token of a table row's first cell, or the first token of a heading's
    text (Markdown decoration ** _ ` [ ] ~ around it is ignored; lines inside ``` / ~~~ code fences are neither).
    A definition is EXCLUDED when its status says "removed", "retired" or "deferred" (a slice moved to a later
    cycle, ABSD playbook ARCH-27; whole word, any case): the row's Status
    cell when its table has a Status column, otherwise the whole row or heading line. An id with at least one
    definition that is not excluded counts as defined.
  REFERENCED in files when it appears anywhere in them as a whole token (ACC-1 is not found in ACC-10 or XACC-1; an
    AC id ACC-1.AC2 also references ACC-1).
A path may be a file or a directory (every *.md inside, recursively); X.md also takes in the parts in a directory X/
when one exists (architecture.md + architecture/NN-*.md). Any artifact may be split that way.

Id families: requirement ACC-1 / ACC-NF-1 / ACC-BR-1 (the area code must not be a reserved code — playbook codes and
TC, DEF, CR, ADR, UJ, SCR, DEBT, RISK, EXT, LL, AR, TF, DQ, F, CLR, WP, INH, TSEAM, CHAR, C, A, OQ, D, UXQ, UXA;
QC is the fixed area code of the Foundation quality capabilities) · ac ACC-1.AC1 · uj UJ-1 · scr SCR-1 ·
ext EXT-PAY-1 · tc TC-0042 (at least four digits) · adr ADR-1 · tseam TSEAM-1 · wp WP-1 · def DEF-3 · inh INH-2.

Requirement source and scope. The requirement source is analysis.md; on routes without it (Mode S without the
Analyst: the brief in brd.md; Mode D: defect.md) the first of brd.md, defect.md that exists is used, with a notice.
analysis.md's scope is the requirements it defines and their ACs; a brief's or defect list's scope is the ACs it
cites (and their requirements) plus the NF/BR requirements it cites — ids it marks removed/retired are left out.
design.md is optional for gate2 and gateT (its checks are then skipped with a notice); architecture.md is optional
for gateT (EXT check skipped). "In a TC row" means inside a table row or heading section that defines a planned TC —
an "Out of scope" line or a spec-defect row mentioning an id is not coverage; in a table with a Requirement column,
only the row's Requirement and Source cells count (an id in Inputs or Purpose is not coverage).

Gates (artifacts read from --working). gate1, gate-ux, gate2 and gateT also fail when cycle.md (in --working) exists and
absd/tooling/cycle_limits.py refuses the round (ABSD:PIPE-10; gate2 and gateT take the round's --slice). Every gate
also fails when a Markdown file in --working or its part folders (evidence/ and briefs/ aside) is over 80,000
characters (RULES §9: split it into an index and parts).
  gate1    analysis.md defines at least one requirement; every functional requirement it defines has an AC id in it
           (NF/BR exempt); every requirement it defines is defined in the catalogue (retired rows do not count). In a
           Mode B cycle (cycle.md) also: no QC-8 or QC-15 criterion (reserved for the cycle before a release) and at
           most 6 criteria per requirement, except ids a brd.md "Foundation scope:" line names with a D-n.
  gate-ux  every UJ and SCR defined in design.md is referenced in its Traceability section (a heading containing
           "Traceability"); every requirement referenced in design.md is defined in the catalogue. Ids whose area code
           the catalogue never uses (UTC-5, SHA-256, ISO-8601) are listed in a notice instead.
  gate2    every requirement in scope, every DEF defined in defect.md (whenever it is in --working), every UJ/SCR
           defined in design.md and every EXT referenced in the requirement source is referenced in architecture.md;
           it defines at least one WP; with a §20.0 slice plan (a table whose first column is Slice), every
           requirement in scope sits in exactly one slice row (ABSD:ARCH-27). gateT --slice Sn: ids named only in
           rows after Sn are due at their own slice.
  gateT    test_plan.md defines at least one TC (none while every DEF binds at re-bind), each TC id once; every AC
           in scope, every NF and BR requirement in scope, every DEF defined in defect.md (whenever it is in --working — or its "### DEF-n" Reproduce section says
           "binds at re-bind: <TCs>"), every UJ/SCR defined in design.md and every EXT referenced in architecture.md is referenced in a TC row; every TC has an oracle source (SPEC:… FACT:… CHAR:…) on its row
           or in its heading's section, and every source resolves (ABSD:ORACLE-1): SPEC:<AC|requirement> exists in
           the source or catalogue (an AC of a catalogue requirement outside this cycle's source — an earlier cycle's
           re-verified TC — resolves through its requirement), SPEC:<UJ|SCR>[.state] exists in design.md, SPEC:architecture only on a TC that
           cites no requirement (ids whose area code no requirement uses, like UTC-5, do not count), FACT:<EXT> is
           VERIFIED in --external-facts (a FACT: source without the register fails the gate),
           CHAR:<INH> is cited in the requirement source; no TSEAM is open (the word "open" in its status); no
           blocking spec defect is open (a row of a table with a "Blocking" column saying yes, whose Status does not
           start with answered, resolved, closed, withdrawn or fixed).
  gate3    the reports the cycle's route produces exist (read from the "Mode:" line of cycle.md: X → audit.md;
           D and R → test_report.md, audit.md, and in Mode D also design_review.md when defect.md says
           "Design QA: yes" or "- Class: UX gap"; S → arch_review.md, test_report.md, audit.md; Q → test_report.md,
           audit.md, and design_review.md when brd.md's cards say "Design QA: yes"; any other mode, or no
           cycle.md → arch_review.md, test_report.md, design_review.md (Verdict: N/A for a product without a visual or
           human-facing output surface), audit.md;
           design_review.md and an arch_review.md the route does not require are read when present); every TC a DEF
           "binds at re-bind" in test_plan.md is planned by then (the clause names TC ids, each defined); each carries
           its verdict on a line outside any table (audit.md "Overall: PASS"; arch_review.md and design_review.md
           "Verdict: PASS" or "Verdict: N/A") and holds no open blocking finding. A finding is a table row whose
           first cell holds an id (F-3, AR-2, TF-12, DQ-1) in a table with a Severity column; it is open when its
           severity is Critical or Major and no row with the same id in that file has a Status, Route or Resolution
           cell that starts with fixed, resolved or accepted-by-user.

usage:
  trace_check.py gate {gate1,gate-ux,gate2,gateT,gate3} [--working absd-project/working]
                 [--catalogue absd-project/catalogue.md] [--external-facts docs/testing/EXTERNAL-FACTS.md]
                 [--json OUT] [--summary-md OUT]
  trace_check.py check --ids {requirement,ac,uj,scr,ext,tc,adr,tseam,wp,def,inh} --defined-in FILE[,FILE...]
                 --referenced-in FILE[,FILE...] [--json OUT] [--summary-md OUT]

Output: one line per check — "✓ <check> (<n> checked)" or "✗ <check>: <n> missing — ID1, ID2" — then GitHub
annotations (::error:: per failed check, ::notice:: / ::warning:: for skipped or suspicious input) and a verdict line.
--summary-md writes the same as Markdown (also appended to $GITHUB_STEP_SUMMARY); --json writes every check.

Exit code: 0 pass, 1 a check failed, 2 usage/input error. Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field

PLAYBOOK_CODES = {"STRAT", "VAR", "ORACLE", "ACCESS", "INTEG", "FAKE", "EXT", "E2E", "TRACE", "GATE", "ESC", "EXPL",
                  "A11Y", "PERF", "RESIL", "VIS", "OPS", "COMPAT", "TCQ", "DSN", "LOC", "ARCH", "CODE", "SEC", "PRIV", "ELIC",
                  "DOD", "XCA", "ENR", "PIPE"}
# Product area codes may not use these (contract §9), so "[UJ-3]" or "ABSD:CODE-4" is never a requirement.
# QC is not reserved: it is the fixed area code of the Foundation quality capabilities (catalogue rows QC-n).
RESERVED = PLAYBOOK_CODES | {"TC", "DEF", "CR", "ADR", "UJ", "SCR", "DEBT", "RISK", "EXT", "LL", "AR", "TF", "DQ", "F",
                             "CLR", "WP", "INH", "TSEAM", "CHAR", "C", "A", "OQ", "D", "UXQ", "UXA"}

REQUIREMENT = r"[A-Z][A-Z0-9]*-(?:NF-|BR-)?\d+"
FAMILIES = {                      # family -> (display name, id pattern)
    "requirement": ("requirement", REQUIREMENT),
    "ac": ("AC", REQUIREMENT + r"\.AC\d+"),
    "uj": ("UJ", r"UJ-\d+"),
    "scr": ("SCR", r"SCR-\d+"),
    "ext": ("EXT", r"EXT-[A-Z][A-Z0-9]*-\d+"),
    "tc": ("TC", r"TC-\d{4,}"),
    "adr": ("ADR", r"ADR-\d+"),
    "tseam": ("TSEAM", r"TSEAM-\d+"),
    "wp": ("WP", r"WP-\d+"),
    "def": ("DEF", r"DEF-\d+"),
    "inh": ("INH", r"INH-\d+"),
}
EXACT = {family: re.compile(pattern) for family, (_, pattern) in FAMILIES.items()}
WHOLE_TOKEN = {family: re.compile(r"(?<![A-Za-z0-9_-])" + pattern + r"(?![A-Za-z0-9_])")
               for family, (_, pattern) in FAMILIES.items()}

DECORATION = "*_`[]~ \t"
TOKEN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?")
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
SEPARATOR_CELL = re.compile(r"^:?-+:?$")
NON_FUNCTIONAL = re.compile(r"-(?:NF|BR)-")
EXCLUDED = re.compile(r"\b(?:removed|retired|deferred)\b", re.IGNORECASE)
OPEN = re.compile(r"\bopen\b", re.IGNORECASE)
ORACLE_SOURCE = re.compile(r"\b(?:SPEC|FACT|CHAR):[ \t]*[^\s|]")
FINDING_ID = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d+\b")
CLOSED = re.compile(r"^[\W_]*(?:fixed|resolved|accepted-by-user)\b", re.IGNORECASE)   # the cell must START with it
RESULT_CLOSED = re.compile(r"^[\W_]*(?:fixed|resolved|accepted)\b", re.IGNORECASE)   # an audit iteration's Result cell
DEFECT_CLOSED = re.compile(r"^[\W_]*(?:answered|resolved|closed|withdrawn|fixed)\b", re.IGNORECASE)
YES = re.compile(r"^[\W_]*(?:yes|y|blocking|true)\b", re.IGNORECASE)
VERDICT = re.compile(r"^[\s*_>#-]*(Overall|Verdict)\s*:[\s*_]*(PASS|FAIL|BLOCKED|N/A)\b", re.IGNORECASE)
SOURCE_REF = re.compile(r"\b(SPEC|FACT|CHAR):[ \t]*([^\s|,;]+)")
VERDICT_OF = {"audit.md": ("Overall", ("PASS",)), "arch_review.md": ("Verdict", ("PASS", "N/A")),
              "design_review.md": ("Verdict", ("PASS", "N/A"))}   # the verdict line gate3 requires per report
BLOCKING = ("critical", "major")
GATE3_REQUIRED = ("arch_review.md", "test_report.md", "design_review.md", "audit.md")   # Mode F, B, C — and when unknown
GATE3_BY_MODE = {"X": ("audit.md",), "D": ("test_report.md", "audit.md"), "R": ("test_report.md", "audit.md"),
                 "S": ("arch_review.md", "test_report.md", "audit.md"),   # Mode S: design_review.md only when visible
                 "Q": ("test_report.md", "audit.md")}   # Mode Q: design_review.md when a card says "Design QA: yes"
GATE3_OPTIONAL = ("arch_review.md", "test_report.md", "design_review.md")
DESIGN_QA_YES = re.compile(r"\bDesign QA:\s*[*_`]*yes\b", re.IGNORECASE)                     # defect.md route line
REBIND = re.compile(r"binds at re-bind:\s*[*_`]*(?!none\b|<)[^\s*_`]", re.IGNORECASE)   # plan §15, a DEF's section
UX_GAP_CLASS = re.compile(r"^\s*[-*]\s*Class:\s*[*_`]*UX gap\b", re.IGNORECASE | re.MULTILINE)   # a DEF's class
REQUIREMENT_SOURCES = ("analysis.md", "brd.md", "defect.md")
MODE_LINE = re.compile(r"\bMode:\s*\**\s*([A-Z])\b")


class InputError(Exception):
    """A missing or unreadable input: exit code 2."""


# --- ids --------------------------------------------------------------------------------------------------------------

def in_family(token: str, family: str) -> bool:
    if not EXACT[family].fullmatch(token):
        return False
    return family not in ("requirement", "ac") or token.split("-")[0] not in RESERVED


def requirement_of(ac: str) -> str:
    return ac.rsplit(".AC", 1)[0]


def natural(token: str) -> list:
    """Sort key: ACC-2 before ACC-10."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", token)]


def first_token(text: str) -> str:
    match = TOKEN.match(text.lstrip(DECORATION))
    return match.group(0) if match else ""


# --- Markdown ---------------------------------------------------------------------------------------------------------

@dataclass
class Definition:
    """One place an id is defined: a table row (first cell) or a heading (first token)."""
    id: str
    status: str    # decides removed/retired/open: the row's Status cell if its table has one, else the whole line
    context: str   # the row, or the heading's whole section (where an oracle source may sit)
    cover: str = ""   # what counts as coverage: a row's Requirement and Source cells when its table has them

    @property
    def excluded(self) -> bool:
        return bool(EXCLUDED.search(self.status))


@dataclass
class Table:
    header: list   # lower-cased header cells; [] when the table has no separator row under its first row
    rows: list     # data rows, each a list of cells


@dataclass
class Doc:
    """An artifact: one file, or an index plus its parts."""
    label: str
    text: str = ""
    definitions: list = field(default_factory=list)
    sections: list = field(default_factory=list)   # (heading text, section text incl. sub-headings)
    tables: list = field(default_factory=list)

    def defined(self, family: str) -> set:
        return {d.id for d in self.definitions if in_family(d.id, family) and not d.excluded}

    def excluded(self, family: str) -> set:
        """Ids whose every definition is marked removed/retired."""
        return {d.id for d in self.definitions if in_family(d.id, family)} - self.defined(family)

    def referenced(self, family: str) -> set:
        return referenced_in(self.text, family)

    def tc_referenced(self, family: str) -> set:
        """Ids referenced inside the rows (or heading sections) that define a planned TC — mentions elsewhere, such as an
        "Out of scope" line or a spec-defect row, are not coverage."""
        found: set = set()
        for d in self.definitions:
            if in_family(d.id, "tc") and not d.excluded:
                found |= referenced_in(d.cover or d.context, family)
        return found


def referenced_in(text: str, family: str) -> set:
    return {token for token in WHOLE_TOKEN[family].findall(text) if in_family(token, family)}


def structural_lines(lines: list[str]) -> list[bool]:
    """False for the lines of a ``` / ~~~ code fence: they are neither headings nor table rows."""
    flags, fence = [], ""
    for line in lines:
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) \
                    and not line[match.end():].strip():
                fence = ""
            flags.append(False)
        elif match:
            fence = match.group(1)
            flags.append(False)
        else:
            flags.append(True)
    return flags


def split_cells(line: str) -> list[str]:
    """The cells of a table row; an escaped pipe (\\|) stays inside its cell. A closing pipe adds one empty cell."""
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())][1:]


def is_separator(cells: list[str]) -> bool:
    filled = [cell for cell in cells if cell]
    return bool(filled) and all(SEPARATOR_CELL.match(cell) for cell in filled)


def cell_at(cells: list[str], index: int) -> str:
    return cells[index] if index < len(cells) else ""


def table_blocks(lines: list[str], structural: list[bool]) -> list[list[str]]:
    blocks, current = [], []
    for line, plain in zip(lines, structural):
        if plain and line.strip().startswith("|"):
            current.append(line)
            continue
        if current:
            blocks.append(current)
        current = []
    if current:
        blocks.append(current)
    return blocks


def parse_table(block: list[str]) -> tuple[Table, list[Definition]]:
    rows = [split_cells(line) for line in block]
    header, first = [], 0
    if len(rows) > 1 and is_separator(rows[1]):
        header, first = [cell.strip(DECORATION).lower() for cell in rows[0]], 2
    status_columns = [index for index, name in enumerate(header) if "status" in name]
    cover_columns = ([index for index, name in enumerate(header) if "requirement" in name or "source" in name]
                     if any("requirement" in name for name in header) else [])
    table, definitions = Table(header, []), []
    for line, cells in zip(block[first:], rows[first:]):
        table.rows.append(cells)
        token = first_token(cells[0])
        if token:
            status = " ".join(cell_at(cells, i) for i in status_columns) if status_columns else line
            cover = " ".join(cell_at(cells, i) for i in cover_columns) if cover_columns else ""
            definitions.append(Definition(token, status, line, cover))
    return table, definitions


def heading_sections(lines: list[str], structural: list[bool]) -> list[tuple[str, str, str]]:
    """(heading line, heading text, section text) — a section runs to the next heading of the same or higher level."""
    headings = []
    for number, line in enumerate(lines):
        match = HEADING.match(line) if structural[number] else None
        if match:
            headings.append((number, len(match.group(1)), (match.group(2) or "").strip()))
    sections = []
    for k, (start, level, text) in enumerate(headings):
        end = next((number for number, other, _ in headings[k + 1:] if other <= level), len(lines))
        sections.append((lines[start], text, "\n".join(lines[start:end])))
    return sections


def parse(text: str, doc: Doc) -> None:
    """Add one file's text, definitions, sections and tables to doc."""
    lines = text.splitlines()
    structural = structural_lines(lines)
    doc.text += text + "\n"
    for line, heading, section in heading_sections(lines, structural):
        doc.sections.append((heading, section))
        token = first_token(heading)
        if token:
            doc.definitions.append(Definition(token, line, section))
    for block in table_blocks(lines, structural):
        table, definitions = parse_table(block)
        doc.tables.append(table)
        doc.definitions += definitions


# --- inputs -----------------------------------------------------------------------------------------------------------

def markdown_files(path: str) -> list[str]:
    """A file; every *.md under a directory; X.md plus the parts in X/ when that directory exists."""
    files = [path] if os.path.isfile(path) else []
    stem, extension = os.path.splitext(path)
    parts = path if os.path.isdir(path) else (stem if extension.lower() == ".md" else "")
    if parts and os.path.isdir(parts):
        for root, dirs, names in os.walk(parts):
            dirs.sort()
            files += [os.path.join(root, name) for name in sorted(names) if name.lower().endswith(".md")]
    return files


def load(paths: list[str], label: str, required: bool = True) -> Doc | None:
    files: list[str] = []
    for path in paths:
        found = markdown_files(path)
        if not found:
            if not required:
                return None
            raise InputError(f"{path}: not found (or a directory without Markdown files)")
        files += [f for f in found if f not in files]
    doc = Doc(label)
    for path in files:
        try:
            with open(path, encoding="utf-8-sig") as f:
                parse(f.read(), doc)
        except (OSError, UnicodeDecodeError) as error:
            raise InputError(f"cannot read {path}: {error}") from error
    return doc


def artifact(working: str, name: str, required: bool = True) -> Doc | None:
    return load([os.path.join(working, name)], name, required)


def split_paths(value: str) -> list[str]:
    paths = [path.strip() for path in value.split(",") if path.strip()]
    if not paths:
        raise InputError(f"no file given in '{value}'")
    return paths


# --- checks -----------------------------------------------------------------------------------------------------------

@dataclass
class Check:
    name: str
    checked: int = 0
    missing: list = field(default_factory=list)
    noun: str = "missing"
    failure: str = ""     # a failure that is not a list of ids

    @property
    def passed(self) -> bool:
        return not self.missing and not self.failure

    def describe(self) -> str:
        if self.failure:
            return f"{self.name}: {self.failure}"
        return f"{self.name}: {len(self.missing)} {self.noun} — {', '.join(self.missing)}"

    def line(self) -> str:
        return f"✓ {self.name} ({self.checked} checked)" if self.passed else f"✗ {self.describe()}"


@dataclass
class Result:
    title: str
    checks: list = field(default_factory=list)
    notes: list = field(default_factory=list)   # (level, text): notice | warning


def coverage(name: str, ids: set, found: set) -> Check:
    return Check(name, len(ids), sorted(ids - found, key=natural))


def at_least_one(name: str, ids: set) -> Check:
    return Check(name, len(ids), failure="" if ids else "none defined")


def duplicate_tcs(plan: Doc) -> list[str]:
    """TC ids with more than one definition not marked removed — two planned tests under one id."""
    seen: dict[str, int] = {}
    for d in plan.definitions:
        if in_family(d.id, "tc") and not d.excluded:
            seen[d.id] = seen.get(d.id, 0) + 1
    return sorted((tc for tc, n in seen.items() if n > 1), key=natural)


def unique_tcs(plan: Doc) -> Check:
    return Check("every TC id is defined once in test_plan.md", len(plan.defined("tc")), duplicate_tcs(plan),
                 noun="defined twice")


def excluded_note(doc: Doc, family: str) -> list[tuple[str, str]]:
    excluded = sorted(doc.excluded(family), key=natural)
    if not excluded:
        return []
    return [("notice", f"{doc.label}: not checked, marked removed/retired — {', '.join(excluded)}")]


def design_checks(result: Result, design: Doc | None, working: str, target: Doc, in_tc_rows: bool = False) -> None:
    """Every UJ and SCR defined in design.md is referenced in target (in its TC rows when in_tc_rows); skipped with a
    notice without design.md."""
    if design is None:
        result.notes.append(("notice", f"design.md not found in {working} — UJ and SCR checks skipped"))
        return
    where = f"a TC row of {target.label}" if in_tc_rows else target.label
    for family in ("uj", "scr"):
        found = target.tc_referenced(family) if in_tc_rows else target.referenced(family)
        result.checks.append(coverage(f"every {FAMILIES[family][0]} defined in design.md is referenced in {where}",
                                      design.defined(family), found))


def gate1(working: str, catalogue_path: str, facts_path: str = "") -> Result:
    analysis = artifact(working, "analysis.md")
    catalogue = load([catalogue_path], os.path.basename(catalogue_path))
    requirements = analysis.defined("requirement")
    functional = {r for r in requirements if not NON_FUNCTIONAL.search(r)}
    with_ac = {requirement_of(ac) for ac in analysis.referenced("ac")}
    result = Result("gate1", [
        at_least_one("analysis.md defines at least one requirement", requirements),
        coverage("every functional requirement defined in analysis.md has an AC in analysis.md", functional, with_ac),
        coverage(f"every requirement defined in analysis.md is defined in {catalogue.label}", requirements,
                 catalogue.defined("requirement")),
    ], excluded_note(analysis, "requirement"))
    question_topics(result, analysis)
    if route_mode(working) == "B":
        foundation_scope(result, working, analysis, catalogue)
    return result


OQ = re.compile(r"\bOQ-\d+\b")
TOPIC = re.compile(r"^[\W_]*(product|operability)\b", re.IGNORECASE)


def question_topics(result: Result, analysis: Doc) -> None:
    """§12 (ABSD:ELIC-19): every open question carries a topic; an operability question takes its recommended default
    (Status defaulted) and blocks nothing — only product questions go to the owner. Skipped for a §12 without a Topic
    column (an analysis written before 3.10.0)."""
    missing, blocking = [], []
    checked = 0
    for table in analysis.tables:
        topic = next((i for i, h in enumerate(table.header) if h.startswith("topic")), None)
        if topic is None:
            continue
        block = [i for i, h in enumerate(table.header) if "blocking" in h]
        for cells in table.rows:
            ids = [m for c in cells for m in OQ.findall(c)]
            if not ids:
                continue
            checked += 1
            kind = TOPIC.match(cell_at(cells, topic))
            if not kind:
                missing.append(ids[0])
            elif kind.group(1).lower() == "operability" and any(YES.match(cell_at(cells, i)) for i in block):
                blocking.append(ids[0])
    if checked:
        result.checks.append(Check("every open question in analysis.md has a topic (product or operability)", checked,
                                   missing, noun="without a topic"))
        result.checks.append(Check("no operability question blocks — it takes its recommended default (ELIC-19)",
                                   checked, blocking, noun="blocking"))


FOUNDATION_RESERVED = ("QC-8", "QC-15")   # deploy and rollback, backup and restore: the cycle before a release
FOUNDATION_MAX_ACS = 6
SCOPE_LINE = re.compile(r"^.*\bFoundation scope:(.*)$", re.MULTILINE)


def foundation_scope(result: Result, working: str, analysis: Doc, catalogue: Doc) -> None:
    """Mode B (ABSD playbook DOD-5, foundation brief): no QC-8 or QC-15 criteria, at most 6 criteria per requirement,
    except ids a brd.md "Foundation scope:" line names together with the user's D-n."""
    brd = artifact(working, "brd.md", required=False)
    allowed: set = set()
    if brd is not None:
        for line in SCOPE_LINE.findall(brd.text):
            if re.search(r"\bD-\d+\b", line):
                allowed |= referenced_in(line, "requirement")
    acs = analysis.defined("ac") | analysis.referenced("ac") | catalogue.defined("ac")   # criteria sit in bullets too
    reserved = sorted({ac for ac in acs if requirement_of(ac) in FOUNDATION_RESERVED
                       and requirement_of(ac) not in allowed}, key=natural)
    result.checks.append(Check("no criterion of a reserved capability (QC-8 deploy, QC-15 backup) in the Foundation",
                               len(FOUNDATION_RESERVED), reserved, noun="reserved for the cycle before a release"))
    per: dict = {}
    for ac in analysis.defined("ac") | analysis.referenced("ac"):
        per.setdefault(requirement_of(ac), set()).add(ac)
    long_ = sorted((f"{r} ({len(v)})" for r, v in per.items()
                    if len(v) > FOUNDATION_MAX_ACS and r not in allowed and r in analysis.defined("requirement")),
                   key=natural)
    result.checks.append(Check(f"every Foundation requirement has at most {FOUNDATION_MAX_ACS} criteria",
                               len(per), long_, noun="over the limit"))


def gate_ux(working: str, catalogue_path: str, facts_path: str = "") -> Result:
    design = artifact(working, "design.md")
    catalogue = load([catalogue_path], os.path.basename(catalogue_path))
    result = Result("gate-ux")
    traceability = "\n".join(section for heading, section in design.sections if "traceability" in heading.lower())
    for family in ("uj", "scr"):
        ids = design.defined(family)
        result.checks.append(coverage(f"every {FAMILIES[family][0]} defined in design.md is referenced in its "
                                      "Traceability section", ids, referenced_in(traceability, family)))
    if not traceability:
        result.notes.append(("warning", "design.md has no heading containing 'Traceability'"))
    areas = {d.id.split("-")[0] for d in catalogue.definitions if in_family(d.id, "requirement")}
    mentioned = design.referenced("requirement")
    unknown_area = {r for r in mentioned if r.split("-")[0] not in areas}
    result.checks.append(coverage(f"every requirement referenced in design.md is defined in {catalogue.label}",
                                  mentioned - unknown_area, catalogue.defined("requirement")))
    if unknown_area:
        result.notes.append(("notice", f"design.md: not checked, area code unknown to {catalogue.label} — "
                                       + ", ".join(sorted(unknown_area, key=natural))))
    return result


def requirement_source(working: str) -> tuple[Doc, list]:
    """analysis.md, or on routes without it the brief (brd.md) or the defect list (defect.md) — with a notice."""
    for name in REQUIREMENT_SOURCES:
        doc = artifact(working, name, required=False)
        if doc is not None:
            notes = [] if name == "analysis.md" else [("notice", f"analysis.md not found — requirements read from {name}")]
            return doc, notes
    raise InputError(f"none of {', '.join(REQUIREMENT_SOURCES)} found in {working}")


def scope_of(source: Doc) -> tuple[set, set]:
    """(requirements, ACs) a cycle must cover. analysis.md defines them; a brief (brd.md, Mode S) or a defect list
    (defect.md, Mode D) cites existing catalogue ids, so its cited ACs — and their requirements — are the scope."""
    if source.label == "analysis.md":
        requirements = source.defined("requirement")
        acs = {ac for ac in source.referenced("ac") if requirement_of(ac) in requirements} - source.excluded("ac")
        return requirements, acs
    text = cited_text(source)
    removed = source.excluded("requirement")
    acs = {ac for ac in referenced_in(text, "ac") - source.excluded("ac") if requirement_of(ac) not in removed}
    cited = {r for r in referenced_in(text, "requirement") if NON_FUNCTIONAL.search(r)}
    return ({requirement_of(ac) for ac in acs} | cited) - removed, acs


def brief_section(doc: Doc) -> str:
    """The Mode S brief or Mode Q cards of brd.md (a section whose heading names either), or ""."""
    return "\n".join(section for heading, section in doc.sections
                     if "mode s brief" in heading.lower() or "mode q card" in heading.lower())


def cited_text(source: Doc) -> str:
    """Where a brief or defect list cites its scope: brd.md's Mode S brief section when it cites an AC or requirement,
    else brd.md without its "Out of scope" section; defect.md without the rows and sections marked removed (a DEF
    moved to another cycle takes its ids with it)."""
    if source.label == "brd.md":
        brief = brief_section(source)
        if referenced_in(brief, "ac") or referenced_in(brief, "requirement"):
            return brief
        return remove_sections(source, "out of scope")
    text = source.text
    for d in source.definitions:
        if d.excluded and d.context in text:
            text = text.replace(d.context, "", 1)
    return text


def remove_sections(doc: Doc, word: str) -> str:
    """The text minus every section whose heading contains word (any case; sub-headings go with it)."""
    text = doc.text
    for heading, section in doc.sections:
        if word in heading.lower() and section in text:
            text = text.replace(section, "", 1)
    return text


def with_brief(working: str, requirements: set, acs: set) -> tuple[set, set, list]:
    """In Mode S with an Analyst delta, analysis.md is the source; the ACs the brief in brd.md cites stay in scope."""
    brd = artifact(working, "brd.md", required=False)
    if brd is None or not referenced_in(brief_section(brd), "ac"):
        return requirements, acs, []
    brief_requirements, brief_acs = scope_of(brd)
    added = sorted((brief_acs - acs) | (brief_requirements - requirements), key=natural)
    notes = [("notice", "brd.md Mode S brief adds to the scope — " + ", ".join(added))] if added else []
    return requirements | brief_requirements, acs | brief_acs, notes


def gate2(working: str, catalogue_path: str, facts_path: str = "") -> Result:
    source, notes = requirement_source(working)
    architecture = artifact(working, "architecture.md")
    design = artifact(working, "design.md", required=False)
    result = Result("gate2", notes=notes + excluded_note(source, "requirement"))
    requirements, acs = scope_of(source)
    if source.label == "analysis.md":
        requirements, acs, brief_notes = with_brief(working, requirements, acs)
        result.notes += brief_notes
    designed = Doc(architecture.label, text=remove_sections(architecture, "upstream issues"))   # §0.2 is not design
    result.checks.append(coverage(f"every requirement in scope of {source.label} is referenced in architecture.md",
                                  requirements, designed.referenced("requirement")))
    defects = source if source.label == "defect.md" else artifact(working, "defect.md", required=False)
    if defects is not None:   # also after a requirements or UX delta added analysis.md to a Mode D cycle
        result.checks.append(coverage("every DEF defined in defect.md is referenced in architecture.md",
                                      defects.defined("def"), designed.referenced("def")))
    design_checks(result, design, working, designed)
    result.checks.append(coverage(f"every EXT referenced in {source.label} is referenced in architecture.md",
                                  source.referenced("ext"), designed.referenced("ext")))
    result.checks.append(at_least_one("architecture.md defines at least one WP", architecture.defined("wp")))
    plan = slice_plan(architecture)
    if plan:   # ABSD:ARCH-27: every requirement in scope sits in one slice
        rows = [row for _, row in plan]
        placed = {token for row in rows for token in referenced_in(row, "requirement")}
        twice = sorted((r for r in requirements if sum(r in referenced_in(row, "requirement") for row in rows) > 1), key=natural)
        result.checks.append(coverage("every requirement in scope is in a row of the §20.0 slice plan", requirements, placed))
        result.checks.append(Check("no requirement sits in two slices", len(requirements), twice, noun="in two slices"))
    issue_count, open_issues = blocking_spec_defects(architecture)
    result.checks.append(Check("no blocking upstream issue in architecture.md is open", issue_count, open_issues,
                               noun="open"))
    return result


def verified_facts(path: str) -> tuple[set, set] | None:
    """(every EXT id in the external-facts register, the VERIFIED ones) — None when the register is absent."""
    if not path or not os.path.exists(path):
        return None
    doc = load([path], os.path.basename(path))
    known, verified = set(), set()
    for table in doc.tables:
        status = [i for i, name in enumerate(table.header) if "status" in name]
        for cells in table.rows:
            fact = first_token(cells[0]) if cells else ""
            if not in_family(fact, "ext"):
                continue
            known.add(fact)
            if any(re.match(r"^[\W_]*verified\b", cell_at(cells, i), re.IGNORECASE) for i in status):
                verified.add(fact)
    return known, verified


def unresolved_sources(plan: Doc, tcs: set, source: Doc, catalogue: Doc | None, design: Doc | None,
                       facts: tuple[set, set] | None) -> list[str]:
    """Oracle sources that do not resolve (ABSD:ORACLE-1): SPEC ids must exist, FACT ids must be VERIFIED, CHAR must
    cite an inherited-behaviour item, and SPEC:architecture is for internal units only (rows citing no requirement)."""
    known_requirements = source.defined("requirement") | source.referenced("requirement")
    if catalogue is not None:
        known_requirements |= catalogue.defined("requirement")
    areas = {r.split("-")[0] for r in known_requirements}   # UTC-5 or SHA-256 in a row is not a requirement
    known_acs = source.referenced("ac")
    current = source.defined("requirement") | source.referenced("requirement")
    # an earlier cycle's AC (a re-verified inherited TC): its requirement is in the catalogue, not in this cycle's
    # source — the AC number lives in an archived analysis, so the catalogue requirement is what resolves it
    earlier = (catalogue.defined("requirement") - current) if catalogue is not None else set()
    ui = (design.defined("uj") | design.defined("scr")) if design is not None else set()
    problems = []
    for d in plan.definitions:
        if d.id not in tcs or d.excluded:
            continue
        for kind, target in SOURCE_REF.findall(d.context):
            target = target.rstrip(".)")
            token = first_token(target)
            bad = ""
            if kind == "SPEC" and target.lower().startswith("architecture"):
                cited = referenced_in(d.context, "requirement") | referenced_in(d.context, "ac")
                if any(r.split("-")[0] in areas for r in cited):
                    bad = "SPEC:architecture on a TC that cites requirements (business oracles cite analysis or design)"
            elif kind == "SPEC":
                if in_family(token, "ac"):
                    bad = "" if token in known_acs or requirement_of(token) in earlier else "unknown AC"
                elif in_family(token, "requirement"):
                    bad = "" if token in known_requirements else "unknown requirement"
                elif in_family(token.split(".")[0], "uj") or in_family(token.split(".")[0], "scr"):
                    if design is not None and token.split(".")[0] not in ui:
                        bad = "unknown UJ/SCR"
                else:
                    bad = "not an id (SPEC:<REQ>[.ACn] · SPEC:<UJ-n|SCR-n>[.state] · SPEC:architecture §x)"
            elif kind == "FACT":
                if not in_family(token, "ext"):
                    bad = "not an EXT id"
                elif facts is not None and token not in facts[1]:
                    bad = "not VERIFIED in the external-facts register" if token in facts[0] else "unknown EXT id"
            elif kind == "CHAR":
                if not in_family(token, "inh"):
                    bad = "not an INH id"
                elif token not in source.referenced("inh"):
                    bad = f"INH id not in {source.label}"
            if bad:
                problems.append(f"{d.id} → {kind}:{target} ({bad})")
    return sorted(set(problems), key=natural)


def blocking_spec_defects(plan: Doc) -> tuple[int, list[str]]:
    """(blocking rows, open blocking rows) of the spec-defect tables (a column named "Blocking"); a row is open while
    its Status does not start with answered/resolved/closed/withdrawn/fixed."""
    count, found = 0, []
    for table in plan.tables:
        blocking = [i for i, name in enumerate(table.header) if "blocking" in name]
        status = [i for i, name in enumerate(table.header) if "status" in name]
        for cells in table.rows:
            if not any(YES.match(cell_at(cells, i)) for i in blocking):
                continue
            count += 1
            if not any(DEFECT_CLOSED.match(cell_at(cells, i)) for i in status):
                found.append(" ".join(cells[:3]).strip()[:80])
    return count, found


def gate_t(working: str, catalogue_path: str, facts_path: str = "", slice_id: str = "") -> Result:
    source, notes = requirement_source(working)
    architecture = artifact(working, "architecture.md", required=False)
    plan = artifact(working, "test_plan.md")
    design = artifact(working, "design.md", required=False)
    catalogue = load([catalogue_path], os.path.basename(catalogue_path), required=False)
    result = Result("gateT", notes=notes + excluded_note(source, "requirement"))
    requirements, acs = scope_of(source)
    if source.label == "analysis.md":
        requirements, acs, brief_notes = with_brief(working, requirements, acs)
        result.notes += brief_notes
    tcs = plan.defined("tc")
    defects = source if source.label == "defect.md" else artifact(working, "defect.md", required=False)
    rebind = {d.id for d in plan.definitions if in_family(d.id, "def") and REBIND.search(d.context)}
    defs = defects.defined("def") if defects is not None else set()
    if not tcs and defs and defs <= rebind:   # Mode D classification: every DEF waits for a source that is not there yet
        result.notes.append(("notice", "no TC yet — every DEF binds at re-bind (ABSD:ORACLE-8)"))
    else:
        result.checks.append(at_least_one("test_plan.md defines at least one TC", tcs))
    result.checks += [
        unique_tcs(plan),
        coverage(f"every AC in scope of {source.label} is referenced in a TC row of test_plan.md", acs,
                 plan.tc_referenced("ac")),
        coverage(f"every NF requirement in scope of {source.label} is referenced in a TC row of test_plan.md",
                 {r for r in requirements if "-NF-" in r}, plan.tc_referenced("requirement")),
        coverage(f"every BR requirement in scope of {source.label} is referenced in a TC row of test_plan.md",
                 {r for r in requirements if "-BR-" in r}, plan.tc_referenced("requirement")),
    ]
    if defects is not None:   # also after a requirements or UX delta added analysis.md to a Mode D cycle
        result.checks.append(coverage("every DEF defined in defect.md is referenced in a TC row of test_plan.md or "
                                      "binds at re-bind", defects.defined("def"), plan.tc_referenced("def") | rebind))
    design_checks(result, design, working, plan, in_tc_rows=True)
    if architecture is None:
        result.notes.append(("notice", f"architecture.md not found in {working} — EXT check skipped (no architecture change on this route)"))
    else:
        result.checks.append(coverage("every EXT referenced in architecture.md is referenced in a TC row of test_plan.md",
                                      architecture.referenced("ext"), plan.tc_referenced("ext")))
    sourced = {d.id for d in plan.definitions if d.id in tcs and not d.excluded and ORACLE_SOURCE.search(d.context)}
    oracle = coverage("every TC defined in test_plan.md has an oracle source (SPEC:, FACT: or CHAR:)", tcs, sourced)
    oracle.noun = "without a source"
    facts = verified_facts(facts_path)
    fact_sources = any(kind == "FACT" for d in plan.definitions if d.id in tcs and not d.excluded
                       for kind, _ in SOURCE_REF.findall(d.context))
    if facts is None and fact_sources:
        result.checks.append(Check("the external-facts register exists (FACT: sources resolve against it)", 1,
                                   failure=f"{facts_path or '(none)'} not found — pass --external-facts <path>"))
    elif facts is None:
        result.notes.append(("notice", f"external-facts register {facts_path or '(none)'} not found — no FACT: source to check"))
    bad_sources = unresolved_sources(plan, tcs, source, catalogue, design, facts)
    resolved = Check("every oracle source resolves (ABSD:ORACLE-1)", len(tcs), bad_sources, noun="unresolved")
    seams = plan.defined("tseam")
    open_seams = {d.id for d in plan.definitions if d.id in seams and not d.excluded and OPEN.search(d.status)}
    defect_count, defects = blocking_spec_defects(plan)
    result.checks += [oracle, resolved,
                      Check("no TSEAM defined in test_plan.md is open", len(seams), sorted(open_seams, key=natural), noun="open"),
                      Check("no blocking spec defect in test_plan.md is open", defect_count, defects, noun="open")]
    if slice_id:
        defer_to_later_slices(result, architecture, slice_id)
    return result


SLICE_ID = re.compile(r"^S\d+[a-z]*$")


def slice_plan(architecture: Doc | None) -> list[tuple[str, str]]:
    """The slice plan (architecture §20.0): a table whose first header cell is "Slice"; (slice id, row text) in order."""
    if architecture is None:
        return []
    for table in architecture.tables:
        if table.header and table.header[0].strip(DECORATION).lower() == "slice":
            return [(first_token(row[0]), " | ".join(row)) for row in table.rows if row and SLICE_ID.match(first_token(row[0]))]
    return []


def defer_to_later_slices(result: Result, architecture: Doc | None, slice_id: str) -> None:
    """--slice Sn (ABSD:ARCH-27): an id is due at the last slice row that names it (a journey or a fact several slices
    share is due at the last of them); an id named in a row after Sn, and an AC of such a requirement, leaves the
    missing lists of this run. An id the plan never names stays due now."""
    plan = slice_plan(architecture)
    ids = [s for s, _ in plan]
    if slice_id not in ids:
        raise InputError(f"slice {slice_id} is not in the slice plan of architecture.md (§20.0 table, first column Slice)"
                         + (f" — plan: {', '.join(ids)}" if ids else " — no slice plan found"))
    cut = ids.index(slice_id) + 1
    families = ("requirement", "ac", "uj", "scr", "ext", "def")
    named_now = {token for _, row in plan[:cut] for family in families for token in referenced_in(row, family)}
    named_later = {token for _, row in plan[cut:] for family in families for token in referenced_in(row, family)}
    later = named_later
    deferred: set = set()
    for check in result.checks:
        keep = []
        for token in check.missing:
            if token in later or (in_family(token, "ac") and requirement_of(token) in later):
                deferred.add(token)
            else:
                keep.append(token)
        check.missing = keep
    scope = "the last slice: everything is due" if cut == len(ids) else f"slices {', '.join(ids[cut:])} later"
    result.title = f"{result.title} ({slice_id})"
    result.notes.append(("notice", f"slice {slice_id} of {len(ids)} ({scope}); deferred to a later slice: "
                         + (", ".join(sorted(deferred, key=natural)) if deferred else "none")))


def open_findings(doc: Doc) -> tuple[int, list[str]]:
    """(number of Critical/Major findings, the open ones as 'F-3 (Major)'). A finding is closed when a Status /
    Route / Resolution cell starts with fixed, resolved or accepted-by-user, or when an audit iteration's Result cell
    (a column whose name starts with "result") starts with fixed, resolved or accepted."""
    blocking: dict[str, str] = {}
    closed: set[str] = set()
    for table in doc.tables:
        severity = [i for i, name in enumerate(table.header) if "severity" in name]
        status = [i for i, name in enumerate(table.header)
                  if any(word in name for word in ("status", "route", "resolution"))]
        result = [i for i, name in enumerate(table.header) if name.strip().startswith("result")]
        for cells in table.rows:
            match = FINDING_ID.search(cells[0])
            if not match:
                continue
            finding = match.group(0)
            if (any(CLOSED.search(cell_at(cells, i)) for i in status)
                    or any(RESULT_CLOSED.search(cell_at(cells, i)) for i in result)):
                closed.add(finding)
            for i in severity:
                level = first_token(cell_at(cells, i)).lower()
                if level in BLOCKING:
                    blocking.setdefault(finding, level.capitalize())
    still_open = sorted(set(blocking) - closed, key=natural)
    return len(blocking), [f"{finding} ({blocking[finding]})" for finding in still_open]


def route_mode(working: str) -> str:
    """The mode letter on the first "Mode:" line of cycle.md, or "" when there is none."""
    cycle = artifact(working, "cycle.md", required=False)
    match = MODE_LINE.search(cycle.text) if cycle is not None else None
    return match.group(1) if match else ""


def gate3(working: str, catalogue_path: str, facts_path: str = "") -> Result:
    mode = route_mode(working)
    required = GATE3_BY_MODE.get(mode, GATE3_REQUIRED)
    defects = artifact(working, "defect.md", required=False) if mode == "D" else None
    if defects is not None and (DESIGN_QA_YES.search(defects.text) or UX_GAP_CLASS.search(defects.text)):
        required = required + ("design_review.md",)   # the fix changes a visual or output surface, or a UX gap
    cards = artifact(working, "brd.md", required=False) if mode == "Q" else None
    if cards is not None and DESIGN_QA_YES.search(brief_section(cards)):
        required = required + ("design_review.md",)   # a visible Mode Q card
    docs = [artifact(working, name) for name in required]
    docs += [doc for doc in (artifact(working, name, required=False) for name in GATE3_OPTIONAL if name not in required)
             if doc]
    result = Result("gate3", notes=[("notice", f"route Mode {mode or '? (no cycle.md — strictest set)'}: requires "
                                               + ", ".join(required))])
    for doc in docs:
        if doc.label not in VERDICT_OF:
            continue
        word, wanted = VERDICT_OF[doc.label]
        verdict = next((m.group(2).upper() for line in doc.text.splitlines()   # VERDICT never matches a table row
                        if (m := VERDICT.match(line)) and m.group(1).lower() == word.lower()), "")
        result.checks.append(Check(f"{doc.label} verdict is {' or '.join(wanted)}", 1,
                                   [] if verdict in wanted else [f"{word}: {verdict or 'missing'}"], noun="not passing"))
    for doc in docs:
        count, still_open = open_findings(doc)
        result.checks.append(Check(f"no open Critical/Major finding in {doc.label}", count, still_open, noun="open"))
    plan = artifact(working, "test_plan.md", required=False)
    if plan is not None and plan.defined("def"):   # a Mode D plan with "### DEF-n" Reproduce sections
        result.checks.append(pending_rebinds(plan))
    return result


def pending_rebinds(plan: Doc) -> Check:
    """At Gate 3 every TC a DEF "binds at re-bind" is planned: the clause names TC ids and each is defined."""
    clauses, unbound = 0, []
    planned = plan.defined("tc")
    for d in plan.definitions:
        if not in_family(d.id, "def"):
            continue
        for line in d.context.splitlines():
            match = REBIND.search(line)
            if not match:
                continue
            clauses += 1
            named = sorted(referenced_in(line[match.start():], "tc"), key=natural)
            if not named:
                unbound.append(f"{d.id} (names no TC)")
            unbound += [f"{d.id} → {tc}" for tc in named if tc not in planned]
    return Check("every TC a DEF binds at re-bind is planned in test_plan.md", clauses, unbound, noun="not planned")


def generic_check(family: str, defined_in: list[str], referenced_in_paths: list[str]) -> Result:
    source = load(defined_in, ", ".join(defined_in))
    target = load(referenced_in_paths, ", ".join(referenced_in_paths))
    name = f"every {FAMILIES[family][0]} defined in {source.label} is referenced in {target.label}"
    return Result("check", [coverage(name, source.defined(family), target.referenced(family))],
                  excluded_note(source, family))


GATES = {"gate1": gate1, "gate-ux": gate_ux, "gate2": gate2, "gateT": gate_t, "gate3": gate3}


# --- output -----------------------------------------------------------------------------------------------------------

LIMIT_STEP = {"gate1": "G1", "gate-ux": "GUX", "gate2": "G2", "gateT": "GT"}
MAX_FILE_CHARS = 80000   # about 20k tokens (RULES §9): a working file above it is split into an index and parts


def size_check(result: Result, working: str) -> None:
    """Every Markdown file in --working and its part folders (evidence/ and briefs/ aside) stays within the artifact
    budget, so no invocation has to read one huge file (RULES §9)."""
    if not os.path.isdir(working):
        return
    over, checked = [], 0
    for root, dirs, files in os.walk(working):
        dirs[:] = [d for d in dirs if d not in ("evidence", "briefs")]
        for name in files:
            if not name.endswith(".md"):
                continue
            path = os.path.join(root, name)
            checked += 1
            with open(path, encoding="utf-8", errors="replace") as f:
                size = len(f.read())
            if size > MAX_FILE_CHARS:
                over.append(f"{os.path.relpath(path, working)} ({size})")
    if over:
        result.checks.append(Check(f"every working file is at most {MAX_FILE_CHARS} characters (split larger ones into "
                                   "an index and parts, RULES §9)", checked, sorted(over), noun="over the budget"))
    else:
        result.notes.append(("notice", f"{checked} working files within {MAX_FILE_CHARS} characters each"))


def limits_check(result: Result, working: str, name: str, slice_id: str) -> None:
    """Every gate run also asks cycle_limits.py whether this round may happen (ABSD:PIPE-10): a refused round fails the
    gate, so the limit holds even when nobody ran `cycle_limits.py check` first. No cycle.md: nothing to check."""
    path = os.path.join(working, "cycle.md")
    if name not in LIMIT_STEP or not os.path.isfile(path):
        return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cycle_limits   # noqa: E402  (same directory)
    try:
        allowed, message = cycle_limits.check(cycle_limits.read_cycle(path), LIMIT_STEP[name], slice_id)
    except cycle_limits.InputError as error:
        result.checks.append(Check("cycle limits readable (cycle_limits.py)", 1, failure=str(error)))
        return
    result.checks.append(Check("cycle limits allow this round (cycle_limits.py)", 1,
                               failure="" if allowed else message))


def report(result: Result, json_out: str | None, summary_md: str | None) -> int:
    failed = [check for check in result.checks if not check.passed]
    if failed:
        verdict = f"{result.title}: FAIL — {len(failed)} of {len(result.checks)} checks failed"
    else:
        verdict = f"{result.title}: PASS — {len(result.checks)} checks passed"
    for check in result.checks:
        print(check.line())
    for level, text in result.notes:
        print(f"::{level}::{text}")
    for check in failed:
        print(f"::error title=trace_check {result.title}::{check.describe()}")
    print(verdict)

    markdown = "\n".join([f"### trace_check {result.title}", "",
                          *(f"- {check.line()}" for check in result.checks),
                          *(f"- {level}: {text}" for level, text in result.notes),
                          "", f"**{verdict}**"]) + "\n"
    for target in filter(None, (summary_md, os.environ.get("GITHUB_STEP_SUMMARY"))):
        with open(target, "a", encoding="utf-8") as out:
            out.write(markdown + "\n")
    if json_out:
        with open(json_out, "w", encoding="utf-8") as out:
            json.dump({
                "title": result.title,
                "passed": not failed,
                "checks": [{"name": c.name, "passed": c.passed, "checked": c.checked, "missing": c.missing,
                            "failure": c.failure} for c in result.checks],
                "notes": [{"level": level, "text": text} for level, text in result.notes],
            }, out, ensure_ascii=False, indent=2)
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", dest="json_out", help="write every check as JSON")
    common.add_argument("--summary-md", help="write the Markdown summary to this file (also appended to $GITHUB_STEP_SUMMARY)")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    gate = commands.add_parser("gate", parents=[common], help="run a gate's preset checks")
    gate.add_argument("name", choices=list(GATES))
    gate.add_argument("--working", default="absd-project/working", help="cycle artifacts (default absd-project/working)")
    gate.add_argument("--catalogue", default="absd-project/catalogue.md", help="requirement catalogue (gate1, gate-ux, gateT)")
    gate.add_argument("--external-facts", default="docs/testing/EXTERNAL-FACTS.md",
                      help="external-facts register: FACT: sources must be VERIFIED there (gateT; skipped with a notice when absent)")
    gate.add_argument("--slice", default="", help="gateT: check the slice plan's slices up to this one (e.g. S2); "
                      "ids named only in later slice rows are due there (ABSD:ARCH-27). gate2, gateT: the slice whose "
                      "round limit applies")
    check = commands.add_parser("check", parents=[common], help="every id of a family defined in A is referenced in B")
    check.add_argument("--ids", required=True, choices=list(FAMILIES))
    check.add_argument("--defined-in", required=True, help="comma-separated files or directories")
    check.add_argument("--referenced-in", required=True, help="comma-separated files or directories")
    args = parser.parse_args(argv)

    try:
        if args.command == "gate":
            if args.slice and args.name not in ("gateT", "gate2"):
                raise InputError("--slice applies to gate2 and gateT only")
            gate_args = (args.working, args.catalogue, args.external_facts) + \
                ((args.slice,) if args.slice and args.name == "gateT" else ())
            result = GATES[args.name](*gate_args)
            limits_check(result, args.working, args.name, args.slice)
            size_check(result, args.working)
        else:
            result = generic_check(args.ids, split_paths(args.defined_in), split_paths(args.referenced_in))
    except InputError as error:
        print(f"::error::{error}")
        return 2
    return report(result, args.json_out, args.summary_md)


if __name__ == "__main__":
    sys.exit(main())
