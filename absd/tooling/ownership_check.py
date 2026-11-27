#!/usr/bin/env python3
"""Ownership check: proves separation of duties and test-before-code ordering from git history.

Every ABSD hand-off is a commit with the trailers `ABSD-Agent: <agent>` and `ABSD-Cycle: C###`. For every commit in
the range this check proves that
  1. it is attributed: exactly one ABSD-Agent trailer naming a known agent (manager, analyst, designer, architect,
     tester, builder, auditor; any case). A commit without the trailer is "unattributed": an error unless
     --allow-unattributed (its files are then not checked). A trailer naming an unknown agent, or several agents, is
     an error even with --allow-unattributed. A missing or malformed ABSD-Cycle trailer is a warning.
  2. every file it adds, changes or deletes is owned by its agent or is "shared". Owners come from, in this order:
       - the built-in table (ABSD contract §5; the context table cannot override it): the kit paths (read-only);
         the agent configuration .claude/, every CLAUDE.md, .github/copilot-instructions.md and
         .github/instructions/ (manager); for absd-project/ the per-cycle artifacts in working/ (also when split
         into working/<artifact>/ parts), working/evidence/<agent>/, the living documents, archive/ and every other
         path under absd-project/ (manager);
       - the table under the first context.md heading containing "Source Layout" (up to the next heading of the same
         or a higher level): its first table with a column named like "Path" or "Glob" (one or more globs per cell,
         separated by commas, spaces or <br>; a cell that is one unfilled `<…>` placeholder is skipped) and a column
         named "Owner" (an agent or "shared", any case).
     The FIRST matching row wins: list specific globs before general ones. Globs match the whole repo-relative path:
     `**` any number of directories (also none), `*` and `?` within one path segment, a trailing `/` the whole
     directory. A file that no row matches is "unowned": a warning, an error with --strict.
  3. with --t-sha (the Tester's Plan & Bind evidence commit, recorded at Gate T; repeat the option for each approved
     Gate T amendment's T-SHA, oldest first — they must form a chain, each descending from the one before):
       a. every builder commit has the first T-SHA as an ancestor; otherwise it is a "production change before
          Gate T";
       b. every test file (tester-owned through the Source Layout table; the Tester's pipeline artifacts are not
          test files) changed by a commit after the first T-SHA that is not itself a T-SHA is listed with commit,
          agent and subject. This is the Auditor's review list: each changed expected value or assertion must cite a
          Gate T amendment (ABSD playbook ORACLE-2). Changes by other agents are already errors under check 2.
     with --slice-t-sha Sn=<sha> (a cycle built slice by slice, ABSD playbook ARCH-27; repeat per slice): each is a
     link of the same chain; a tester commit between the previous link and a slice's link is that slice's Plan &
     Bind, not a change after Gate T; a builder commit whose subject names a WP of slice Sn (the architecture's
     §20.0 slice plan in --working) must descend from Sn's link — otherwise "production change before Gate T of Sn".

  4. review before code (ABSD playbook ARCH-28): a tester or builder commit that changes a path outside absd-project/
     must have, between it and the last architect commit to architecture.md (or its parts) before it, an auditor
     commit to arch_review.md (or its parts) — no test binding and no code on a blueprint change nobody reviewed
     (the Tester's Facts — docs/testing/ and recordings only — may answer the blueprint before its review).
     Checked only for architect commits in the range; --no-review-order turns it off (a kit test only).

Kit-sync commits carry the trailer `ABSD-Sync: <install|upgrade|migrate-v1> <version>` instead of ABSD-Agent (absd_sync.py
prints the command): they may change the kit paths (absd/, .claude/agents/*.md, .github/agents/*.agent.md), ADD the
product-owned seeds, complete .claude/settings.json and CLAUDE.md, write absd-project/upgrade-local-edits.md and make
the v1 migration's moves — nothing else — and only between cycles: a kit-sync commit between two commits of one cycle
is an error (RULES §5: kit syncs land on the default branch between cycles). The kit paths are read-only for every agent.

Repairing a committed violation (history is never rewritten): the Manager reverts the violating commit's changes in a
commit of its own that carries, per repaired commit, the trailer `ABSD-Repair: <sha> D-<n>` (D-n: the user's recorded
decision). The repaired commit must be in the range and earlier than the repair commit, and the repair commit must
touch every file the repaired commit changed outside its agent's own paths (all its files when it was unattributed);
then the repaired commit's attribution and ownership errors become notices ("repaired by <repair sha> under D-<n>"),
and the repair commit may change those foreign files (only those) whoever owns them. A malformed trailer, a missing D-n, a commit outside the range or later than the repair, a repair not
attributed to the manager, or a repair that leaves a file of the repaired commit untouched is an error on the repair
commit. The owner re-commits the content it wants afterwards, in its own commit.

A merge commit whose result equals one of its parents for every file is skipped with a notice. A merge that carries
changes of its own (a conflict resolution, or an "evil merge" that edits a file neither side changed that way: the
files its combined diff lists) is checked like any commit, with those files. --include-merges checks every merge
with every file that differs from any parent. Git reads trailers only from the LAST paragraph of the message, so write both in one paragraph:
  git commit -m "absd(C001): WP-01 — builder" -m $'ABSD-Agent: builder\\nABSD-Cycle: C001'
  git commit -m "absd(C001): WP-01 — builder" --trailer "ABSD-Agent: builder" --trailer "ABSD-Cycle: C001"

usage:
  ownership_check.py [--repo .] [--context absd-project/context.md] [--range <rev-range> | --base main]
                     [--t-sha <sha> [--t-sha <amendment sha> ...]] [--slice-t-sha Sn=<sha> ...] [--working <dir>]
                     [--allow-unattributed] [--strict] [--include-merges]
                     [--json ownership.json] [--summary-md ownership.md]

--range defaults to <merge-base of HEAD and --base>..HEAD. A relative --context path is read from --repo.
A range with no commits (the default branch right after a merge) passes with a notice: there is nothing to check.
Exit code: 0 pass, 1 check failed, 2 usage/input error. Python 3.9+ and git 2.22+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass, field

AGENTS = ("manager", "analyst", "designer", "architect", "tester", "builder", "auditor")
SHARED = "shared"
OWNERS = AGENTS + (SHARED,)
UNOWNED = "unowned"
UNATTRIBUTED = "unattributed"   # no ABSD-Agent trailer
INVALID = "invalid"             # an ABSD-Agent trailer that names no single known agent
BUILT_IN = "built-in"
SYNC = "sync"                   # a kit install/upgrade/migrate-v1 commit: trailer "ABSD-Sync: <operation> <version>"
KIT = "kit"                     # owner of the vendored kit paths: read-only for every agent
KIT_GLOBS = ("absd/", ".claude/agents/*.md", ".github/agents/*.agent.md")
# The product's agent configuration (settings, hooks, permissions, instructions): the Manager's, so no worker can
# switch off the hook or rewrite its own instructions. absd_sync.py seeds them in kit-sync commits.
CONFIG_GLOBS = (".claude/", "**/CLAUDE.md", ".github/copilot-instructions.md", ".github/instructions/")
V1_PATHS = ("working/", ".claude/working/", "archive/", ".claude/archive/")
PROJECT_DIR = "absd-project"

# ABSD contract §5: pipeline artifacts and living documents under absd-project/, by owner.
ARTIFACTS = {
    "manager": ("working/cycle.md", "working/brd.md", "working/defect.md", "context.md", "lessons.md", "archive/"),
    "analyst": ("working/analysis.md", "catalogue.md"),
    "designer": ("working/design.md", "working/design_review.md", "design-system.md"),
    "architect": ("working/architecture.md",),
    "tester": ("working/test_plan.md", "working/test_report.md"),
    "builder": ("working/build_log.md", "working/clarification_needed.md"),
    "auditor": ("working/arch_review.md", "working/audit.md"),
}

LOG_FIELDS = ("%H", "%P", "%an", "%s", "%(trailers:key=ABSD-Agent,valueonly)", "%(trailers:key=ABSD-Cycle,valueonly)",
              "%(trailers:key=ABSD-Sync,valueonly)", "%(trailers:key=ABSD-Repair,valueonly)", "%b")
LOG_FORMAT = "%x1f".join(LOG_FIELDS) + "%x1e"
AGENT_LINE = re.compile(r"^ABSD-Agent\s*:", re.IGNORECASE | re.MULTILINE)
CYCLE_ID = re.compile(r"C\d{3,}")
REPAIR_VALUE = re.compile(r"([0-9a-fA-F]{4,40})\s+(D-\d+)")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
SEPARATOR_CELL = re.compile(r":?-{3,}:?")
GLOB_SEPARATORS = re.compile(r"<br\s*/?>|[,\s]+")
PLACEHOLDER = re.compile(r"<(?!br\b)[^<>]*>")   # a whole path cell that is a template placeholder


sys.dont_write_bytecode = True   # no __pycache__ in the kit: an untracked file breaks every clean-tree hand-off
sys.pycache_prefix = os.path.join(os.devnull, "absd")   # and never load bytecode the manifest does not cover
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from absd_sync import LOCAL_EDITS, MERGED_SEEDS, SEEDS  # noqa: E402  (what a kit-sync commit may add or change)

SEED_PATHS = frozenset(destination for _, destination in SEEDS)


class InputError(Exception):
    """Unreadable or malformed input: exit code 2."""


class GitError(Exception):
    """A git command failed: exit code 2."""


# --- ownership rules --------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Rule:
    glob: str
    owner: str
    origin: str             # BUILT_IN or "<context file>:<line>"
    regex: re.Pattern


def glob_regex(glob: str) -> re.Pattern:
    """`**` any number of directories (also none), `*` any characters and `?` one character within a path segment,
    a trailing `/` everything under that directory. Matched against the whole repo-relative path."""
    pattern = glob[2:] if glob.startswith("./") else glob
    pattern = pattern.lstrip("/")
    if pattern.endswith("/"):
        pattern += "**"
    parts, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i) and (i == 0 or pattern[i - 1] == "/"):
            parts.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            parts.append(".*")
            i += 2
        elif pattern[i] == "*":
            parts.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            parts.append("[^/]")
            i += 1
        else:
            parts.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(parts))


def make_rule(glob: str, owner: str, origin: str) -> Rule:
    return Rule(glob=glob, owner=owner, origin=origin, regex=glob_regex(glob))


def kit_rules() -> list[Rule]:
    """The vendored kit: read-only for every agent; only kit-sync commits (ABSD-Sync trailer) change it."""
    return [make_rule(glob, KIT, BUILT_IN) for glob in KIT_GLOBS]


def built_in_rules() -> list[Rule]:
    """The kit paths, the agent configuration (manager), then the contract's artifact ownership. A per-cycle artifact
    working/<name>.md may be split into working/<name>/NN-<part>.md parts; each agent keeps its evidence in
    working/evidence/<agent>/."""
    globs = []
    for owner, paths in ARTIFACTS.items():
        for path in paths:
            globs.append((path, owner))
            if path.startswith("working/") and path.endswith(".md"):
                globs.append((path[:-len(".md")] + "/", owner))
    globs += [(f"working/evidence/{agent}/", agent) for agent in AGENTS]
    globs.append(("", "manager"))   # anything else under absd-project/ (notes, a stray file) is the Manager's
    return (kit_rules() + [make_rule(glob, "manager", BUILT_IN) for glob in CONFIG_GLOBS]
            + [make_rule(f"{PROJECT_DIR}/{glob}", owner, BUILT_IN) for glob, owner in globs])


def owner_of(path: str, rules: list[Rule]) -> tuple[str, Rule | None]:
    """The owner of a repo-relative path: the first rule whose glob matches it wins."""
    for rule in rules:
        if rule.regex.fullmatch(path):
            return rule.owner, rule
    return UNOWNED, None


# --- context.md -------------------------------------------------------------------------------------------------

def table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def plain(cell: str) -> str:
    return cell.strip().strip("*`").strip()


def layout_section(lines: list[str], path: str) -> list[tuple[int, str]]:
    """(line number, text) of the lines under the first heading containing "Source Layout", up to the next heading
    of the same or a higher level."""
    level = 0
    section: list[tuple[int, str]] = []
    for number, line in enumerate(lines, start=1):
        heading = HEADING.match(line)
        if not level:
            if heading and "source layout" in heading.group(2).lower():
                level = len(heading.group(1))
            continue
        if heading and len(heading.group(1)) <= level:
            break
        section.append((number, line))
    if not level:
        raise InputError(f'{path}: no heading containing "Source Layout"')
    return section


def markdown_tables(section: list[tuple[int, str]]) -> list[list[tuple[int, str]]]:
    """Runs of consecutive lines that start with `|`."""
    tables, current = [], []
    for number, line in section:
        if line.strip().startswith("|"):
            current.append((number, line))
        elif current:
            tables.append(current)
            current = []
    if current:
        tables.append(current)
    return tables


def table_rules(rows: list[tuple[int, str]], path_col: int, owner_col: int, path: str) -> list[Rule]:
    rules = []
    for number, line in rows:
        cells = table_cells(line)
        if all(SEPARATOR_CELL.fullmatch(cell) for cell in cells if cell):
            continue
        origin = f"{path}:{number}"
        if max(path_col, owner_col) >= len(cells):
            raise InputError(f"{origin}: the row has {len(cells)} cells — it needs its Path/Glob and Owner cells")
        owner = plain(cells[owner_col]).lower()
        if owner not in OWNERS:
            raise InputError(f"{origin}: unknown owner '{cells[owner_col]}' — use one of {', '.join(OWNERS)}")
        path_cell = cells[path_col].replace("`", "").strip()
        if PLACEHOLDER.fullmatch(path_cell):
            continue   # an unfilled template row (`<src/**>`, `<test runner configs>`) owns nothing
        globs = [glob for glob in GLOB_SEPARATORS.split(path_cell) if glob]
        if not globs:
            raise InputError(f"{origin}: the row has no path glob")
        rules += [make_rule(glob, owner, origin) for glob in globs]
    return rules


def read_source_layout(path: str) -> list[Rule]:
    """Ownership rules from the Source Layout table of context.md, in row order."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for table in markdown_tables(layout_section(lines, path)):
        header = [plain(cell).lower() for cell in table_cells(table[0][1])]
        path_col = next((i for i, name in enumerate(header) if "path" in name or "glob" in name), None)
        owner_col = next((i for i, name in enumerate(header) if "owner" in name), None)
        if path_col is None or owner_col is None:
            continue
        rules = table_rules(table[1:], path_col, owner_col, path)
        if not rules:
            raise InputError(f"{path}:{table[0][0]}: the Source Layout table has no rows")
        return rules
    raise InputError(f'{path}: no table with a "Path" or "Glob" column and an "Owner" column under the Source Layout heading')


# --- git --------------------------------------------------------------------------------------------------------

@dataclass
class Commit:
    sha: str
    parents: list
    author: str
    subject: str
    agent: str                  # a known agent, UNATTRIBUTED or INVALID
    problem: str                # why the commit is not attributed ("" when it is)
    cycles: list
    files: list = field(default_factory=list)
    deleted: set = field(default_factory=set)   # the subset of files the commit deletes
    added: set = field(default_factory=set)     # the subset of files the commit adds
    repairs: list = field(default_factory=list)  # raw ABSD-Repair trailer values

    @property
    def short(self) -> str:
        return self.sha[:7]

    @property
    def is_merge(self) -> bool:
        return len(self.parents) > 1


def run_git(repo: str, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError as error:
        raise GitError("git is not installed") from error


def git(repo: str, *args: str) -> str:
    result = run_git(repo, *args)
    if result.returncode != 0:
        raise GitError(f"git {args[0]} failed: {result.stderr.strip() or f'exit code {result.returncode}'}")
    return result.stdout


def is_ancestor(repo: str, ancestor: str, commit: str) -> bool:
    result = run_git(repo, "merge-base", "--is-ancestor", ancestor, commit)
    if result.returncode not in (0, 1):
        raise GitError(f"git merge-base --is-ancestor failed: {result.stderr.strip()}")
    return result.returncode == 0


def attribute(agent_trailers: str, body: str) -> tuple[str, str]:
    """(agent, problem) from the ABSD-Agent trailer values of one commit."""
    names = sorted({value.strip().lower() for value in agent_trailers.splitlines() if value.strip()})
    if not names:
        if AGENT_LINE.search(body):
            return UNATTRIBUTED, "its ABSD-Agent line is not in the message's last paragraph, so git does not read it as a trailer"
        return UNATTRIBUTED, "no ABSD-Agent trailer"
    if len(names) > 1:
        return INVALID, f"several agents in ABSD-Agent trailers ({', '.join(names)})"
    if names[0] not in AGENTS:
        return INVALID, f"unknown agent '{names[0]}' in the ABSD-Agent trailer"
    return names[0], ""


def read_commits(repo: str, rev_range: str) -> list[Commit]:
    """Commits in the range, oldest first."""
    out = git(repo, "log", "--topo-order", "--reverse", f"--format={LOG_FORMAT}", rev_range, "--")
    commits = []
    for record in out.split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, parents, author, subject, agents, cycles, sync, repairs, body = record.split("\x1f", len(LOG_FIELDS) - 1)
        agent, problem = attribute(agents, body)
        if sync.strip():
            agent, problem = (SYNC, "") if agent == UNATTRIBUTED else (INVALID, "both ABSD-Agent and ABSD-Sync trailers")
        commits.append(Commit(sha=sha, parents=parents.split(), author=author, subject=subject, agent=agent,
                              problem=problem, cycles=sorted({c.strip() for c in cycles.splitlines() if c.strip()}),
                              repairs=[r.strip() for r in repairs.splitlines() if r.strip()]))
    return commits


def changed_files(repo: str, sha: str) -> tuple[list[str], set[str], set[str]]:
    """(every path the commit adds, changes or deletes; the deleted ones; the added ones) — a rename is its old and its
    new path."""
    out = git(repo, "diff-tree", "--no-commit-id", "--name-status", "-r", "-m", "--root", "--no-renames", "-z", sha)
    fields = out.split("\0")
    files, deleted, added = set(), set(), set()
    for status, path in zip(fields[0::2], fields[1::2]):
        if not status or not path:
            continue
        files.add(path)
        if status.startswith("D"):
            deleted.add(path)
        elif status.startswith("A"):
            added.add(path)
    return sorted(files), deleted, added


def merge_own_files(repo: str, sha: str) -> tuple[list[str], set[str], set[str]]:
    """The files a merge changes on its own — those that differ from EVERY parent (git's combined diff)."""
    out = git(repo, "diff-tree", "--cc", "--no-commit-id", "--name-status", "-r", "--no-renames", "-z", sha)
    fields = out.split("\0")
    files, deleted, added = set(), set(), set()
    for status, path in zip(fields[0::2], fields[1::2]):
        if not status or not path:
            continue
        files.add(path)
        if set(status) == {"D"}:
            deleted.add(path)
        elif set(status) == {"A"}:
            added.add(path)
    return sorted(files), deleted, added


def is_archive_move(commit: Commit, path: str) -> bool:
    """The Manager archives a cycle by moving every per-cycle artifact out of working/ into archive/ (RULES §1):
    deleting another agent's file there in a commit that also adds archive files is that move, not authorship. Writing
    or changing such a file, or deleting it without archiving, is still a violation."""
    return (commit.agent == "manager" and path in commit.deleted
            and path.startswith(f"{PROJECT_DIR}/working/")
            and any(added.startswith(f"{PROJECT_DIR}/archive/") for added in commit.added))


def default_range(repo: str, base: str) -> str:
    return git(repo, "merge-base", "HEAD", base).strip() + "..HEAD"


def resolve_commit(repo: str, revision: str) -> str:
    return git(repo, "rev-parse", "--verify", f"{revision}^{{commit}}").strip()


# --- checks -----------------------------------------------------------------------------------------------------

@dataclass
class Findings:
    errors: list = field(default_factory=list)      # (title, message)
    warnings: list = field(default_factory=list)    # (title, message)
    review: list = field(default_factory=list)      # (path, Commit)
    notices: list = field(default_factory=list)     # (title, message): errors of repaired commits
    repaired: dict = field(default_factory=dict)    # sha of a repaired commit -> (repair short sha, D-n)
    repair_files: dict = field(default_factory=dict)  # sha of a repair commit -> files it may change whoever owns them

    def error(self, commit: "Commit", title: str, message: str) -> None:
        """An error of `commit`, or a notice when an ABSD-Repair commit repaired it."""
        if commit.sha in self.repaired:
            short, decision = self.repaired[commit.sha]
            self.notices.append((title, f"{message} — repaired by {short} under {decision}"))
        else:
            self.errors.append((title, message))


def describe(commit: Commit) -> str:
    return f"{commit.short} ({commit.agent}) '{commit.subject}'"


def check_attribution(commits: list[Commit], allow_unattributed: bool, findings: Findings) -> None:
    for commit in commits:
        if commit.agent == UNATTRIBUTED:
            if allow_unattributed:
                findings.warnings.append(("unattributed", f"{describe(commit)}: {commit.problem}"))
            else:
                findings.error(commit, "unattributed", f"{describe(commit)}: {commit.problem}")
        elif commit.agent == INVALID:
            findings.error(commit, "unattributed", f"{describe(commit)}: {commit.problem}")
        elif commit.agent != SYNC and (len(commit.cycles) != 1 or not CYCLE_ID.fullmatch(commit.cycles[0])):
            found = ", ".join(commit.cycles) or "none"
            findings.warnings.append(("cycle trailer", f"{describe(commit)}: expected one `ABSD-Cycle: C###` trailer, found {found}"))


def sync_allows(commit: Commit, path: str, rules: list[Rule]) -> bool:
    """A kit-sync commit (absd_sync.py install / upgrade / migrate-v1) may change kit paths, ADD the product-owned
    seeds, complete .claude/settings.json and CLAUDE.md (install), write the upgrade's local-edits record, and make the
    v1 migration's moves (v1 working/archive paths out, absd-project/ context and archive in)."""
    if owner_of(path, kit_rules())[0] == KIT:
        return True
    if (path in commit.added and path in SEED_PATHS) or path in MERGED_SEEDS or path == LOCAL_EDITS:
        return True
    if path in commit.deleted and path.startswith(V1_PATHS):
        return True
    return path in commit.added and (path == f"{PROJECT_DIR}/context.md" or path.startswith(f"{PROJECT_DIR}/archive/"))


def check_sync_placement(commits: list[Commit], findings: Findings) -> None:
    """A kit-sync commit is never inside a cycle: no cycle id appears both before and after it in the range."""
    for index, commit in enumerate(commits):
        if commit.agent != SYNC:
            continue
        before = {c for other in commits[:index] for c in other.cycles}
        after = {c for other in commits[index + 1:] for c in other.cycles}
        inside = sorted(before & after)
        if inside:
            findings.errors.append(("ownership", f"{describe(commit)} (kit sync) sits inside cycle {', '.join(inside)}: "
                                    "kit syncs are committed on the default branch between cycles (RULES §5)"))


def check_ownership(commits: list[Commit], rules: list[Rule], strict: bool, findings: Findings) -> None:
    unowned: dict[str, list[Commit]] = defaultdict(list)
    for commit in commits:
        if commit.agent == SYNC:
            for path in commit.files:
                if not sync_allows(commit, path, rules):
                    findings.errors.append(("ownership", f"{describe(commit)} (kit sync) changed {path}: a kit-sync "
                                            "commit may only change kit paths, add seeds, complete the settings and CLAUDE.md, record "
                                            "local kit edits and make v1 migration moves"))
            continue
        if commit.agent not in AGENTS:
            continue
        for path in commit.files:
            owner, rule = owner_of(path, rules)
            if owner == UNOWNED:
                unowned[path].append(commit)
            elif (owner not in (commit.agent, SHARED) and not is_archive_move(commit, path)
                  and path not in findings.repair_files.get(commit.sha, ())):
                findings.error(commit, "ownership", f"{describe(commit)} changed {path}, owned by {owner} ({rule.origin}: {rule.glob})")
    for path, touching in sorted(unowned.items()):
        message = f"{path} matches no Source Layout row (changed by {', '.join(f'{c.short} ({c.agent})' for c in touching)})"
        (findings.errors if strict else findings.warnings).append(("unowned", message))


def foreign_files(commit: Commit, rules: list[Rule]) -> list[str]:
    """The files of `commit` its own agent may not change: all of them when it is not attributed to an agent."""
    if commit.agent not in AGENTS:
        return list(commit.files)
    return [path for path in commit.files
            if owner_of(path, rules)[0] not in (commit.agent, SHARED, UNOWNED) and not is_archive_move(commit, path)]


def check_repairs(repo: str, commits: list[Commit], rules: list[Rule], findings: Findings) -> None:
    """Read the ABSD-Repair trailers: a valid one marks its commit repaired and lets the repair touch the files the
    repaired commit changed outside its own paths (its own files stay as they are)."""
    order = {commit.sha: index for index, commit in enumerate(commits)}
    for index, commit in enumerate(commits):
        for value in commit.repairs:
            match = REPAIR_VALUE.fullmatch(value)
            problem = ""
            if commit.agent != "manager":
                problem = "only the manager may repair a commit"
            elif not match:
                problem = f"malformed trailer 'ABSD-Repair: {value}' (expected `ABSD-Repair: <sha> D-<n>`)"
            else:
                result = run_git(repo, "rev-parse", "--verify", "--quiet", f"{match.group(1)}^{{commit}}")
                target = result.stdout.strip() if result.returncode == 0 else ""
                repaired = commits[order[target]] if target in order else None
                if repaired is None:
                    problem = f"ABSD-Repair names {match.group(1)}, which is not a commit in the checked range"
                elif order[target] >= index:
                    problem = f"ABSD-Repair names {repaired.short}, which is not earlier than the repair"
                else:
                    foreign = foreign_files(repaired, rules)
                    untouched = sorted(set(foreign) - set(commit.files))
                    if untouched:
                        problem = f"the repair of {repaired.short} leaves its foreign files untouched: {', '.join(untouched)}"
                    else:
                        findings.repaired[repaired.sha] = (commit.short, match.group(2))
                        findings.repair_files.setdefault(commit.sha, set()).update(foreign)
            if problem:
                findings.errors.append(("repair", f"{describe(commit)}: {problem}"))


def check_chain(repo: str, t_shas: list[str]) -> None:
    for earlier, later in zip(t_shas, t_shas[1:]):
        if earlier == later or not is_ancestor(repo, earlier, later):
            raise InputError(f"--t-sha values must form a chain, oldest first: {later[:7]} does not descend from {earlier[:7]}")


def ordered_chain(repo: str, links: list[str]) -> list[str]:
    """--t-sha links in the given order, with the slice links placed by ancestry (they must all lie on one line)."""
    chain: list[str] = []
    for sha in links:
        if sha in chain:
            raise InputError(f"T-SHA {sha[:7]} is given twice")
        at = len(chain)
        for i, other in enumerate(chain):
            if is_ancestor(repo, sha, other):
                at = i
                break
        chain.insert(at, sha)
    check_chain(repo, chain)
    return chain


WP_ID = re.compile(r"\bWP-\d+\b")
SLICE_ID = re.compile(r"^S\d+[a-z]*$")


def slice_of_wp(working: str) -> dict[str, str]:
    """WP id -> slice id from the §20.0 slice plan (a table whose first column is Slice) in working/architecture.md
    and its parts; {} without one."""
    paths = [os.path.join(working, "architecture.md")]
    parts = os.path.join(working, "architecture")
    if os.path.isdir(parts):
        paths += sorted(os.path.join(d, f) for d, _, files in os.walk(parts) for f in files if f.endswith(".md"))
    mapping: dict[str, str] = {}
    for path in paths:
        if not os.path.isfile(path):
            continue
        header: list[str] = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.lstrip().startswith("|"):
                    header = []
                    continue
                cells = [plain(c) for c in table_cells(line)]
                if not header:
                    header = [c.lower() for c in cells]
                    continue
                if header[0] != "slice" or all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                    continue
                wp_col = next((i for i, h in enumerate(header) if h.startswith("wp")), None)
                if wp_col is not None and wp_col < len(cells) and SLICE_ID.match(cells[0]):
                    for wp in WP_ID.findall(cells[wp_col]):
                        mapping[wp] = cells[0]
    return mapping


ARCHITECTURE = re.compile(rf"^{PROJECT_DIR}/working/architecture(\.md$|/)")
ARCH_REVIEW = re.compile(rf"^{PROJECT_DIR}/working/arch_review(\.md$|/)")


def check_review_order(repo: str, commits: list[Commit], findings: "Findings") -> None:
    """Every tester or builder product commit follows a review of the latest blueprint change before it."""
    blueprint = [c for c in commits if c.agent == "architect" and any(ARCHITECTURE.match(f) for f in c.files)]
    if not blueprint:
        return
    reviews = [c for c in commits if c.agent == "auditor" and any(ARCH_REVIEW.match(f) for f in c.files)]
    for commit in commits:
        if commit.agent not in ("tester", "builder"):
            continue
        product = [f for f in commit.files if not f.startswith(PROJECT_DIR + "/")]
        if not product or (commit.agent == "tester" and all(f.startswith("docs/testing/") or "/recordings/" in f
                                                            for f in product)):
            continue   # pipeline records, or the Tester's Facts (living docs and recordings) — no test binding, no code
        before = [b for b in blueprint if is_ancestor(repo, b.sha, commit.sha)]
        if not before:
            continue
        latest = max(before, key=lambda b: sum(is_ancestor(repo, o.sha, b.sha) for o in before))
        if not any(is_ancestor(repo, latest.sha, r.sha) and is_ancestor(repo, r.sha, commit.sha) for r in reviews):
            findings.errors.append(("Review order", f"{describe(commit)} builds on blueprint change {latest.short} that no "
                                                    "auditor review commit follows (ARCH-28)"))


def check_gate_t(repo: str, commits: list[Commit], rules: list[Rule], t_shas: list[str], findings: Findings,
                 slice_links: dict[str, str] | None = None, wp_slices: dict[str, str] | None = None) -> None:
    first = t_shas[0]
    slice_links = slice_links or {}
    wp_slices = wp_slices or {}
    previous = {link: t_shas[i - 1] for i, link in enumerate(t_shas) if i}
    binding = [(previous[link], link) for link in slice_links.values() if link in previous]
    for commit in commits:
        descends = is_ancestor(repo, first, commit.sha)
        if commit.agent == "builder" and not descends:
            findings.errors.append(("Gate T order", f"production change before Gate T: {describe(commit)} does not descend from T-SHA {first[:7]}"))
        if commit.agent == "builder":
            for wp in sorted(set(WP_ID.findall(commit.subject))):
                slice_id = wp_slices.get(wp)
                if slice_id is None:
                    continue
                link = slice_links.get(slice_id)
                if link is None:
                    findings.errors.append(("Gate T order", f"{describe(commit)} builds {wp} of slice {slice_id}, but no --slice-t-sha {slice_id}=<sha> was given"))
                elif not is_ancestor(repo, link, commit.sha):
                    findings.errors.append(("Gate T order", f"production change before Gate T of {slice_id}: {describe(commit)} does not descend from its T-SHA {link[:7]}"))
        if not descends or commit.sha in t_shas:
            continue
        if commit.agent == "tester" and any(is_ancestor(repo, start, commit.sha) and is_ancestor(repo, commit.sha, end)
                                            for start, end in binding):
            continue   # a slice's Plan & Bind (its tests before its T-SHA), not a change after Gate T
        for path in commit.files:
            owner, rule = owner_of(path, rules)
            if owner == "tester" and rule.origin != BUILT_IN:
                findings.review.append((path, commit))


# --- report -----------------------------------------------------------------------------------------------------

def agent_stats(commits: list[Commit]) -> dict[str, dict]:
    stats: dict[str, dict] = {}
    for label in AGENTS + (SYNC, UNATTRIBUTED, INVALID):
        mine = [c for c in commits if c.agent == label]
        if mine:
            stats[label] = {"commits": len(mine), "files": len({path for c in mine for path in c.files})}
    return stats


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def markdown(rev_range: str, checked: list[Commit], merges: list[Commit], t_shas: list[str], findings: Findings) -> str:
    verdict = "FAILED" if findings.errors else "passed"
    facts = [f"range `{rev_range}`", f"{len(checked)} commits checked"]
    if merges:
        facts.append(f"{len(merges)} merge commits skipped")
    if t_shas:
        facts.append("T-SHA " + " → ".join(f"`{sha[:7]}`" for sha in t_shas))
    lines = [f"### Ownership check — {verdict}", " · ".join(facts), "", "| Agent | Commits | Files |", "|---|---|---|"]
    lines += [f"| {agent} | {s['commits']} | {s['files']} |" for agent, s in agent_stats(checked).items()]
    for heading, items in (("Violations", findings.errors), ("Repaired", findings.notices), ("Warnings", findings.warnings)):
        if items:
            lines += ["", f"**{heading} ({len(items)})**", *[f"- {message}" for _, message in items]]
    if t_shas:
        lines += ["", f"**Test files changed after Gate T ({len(findings.review)})** — each changed expected value or "
                      "assertion must cite a Gate T amendment"]
        if findings.review:
            lines += ["", "| File | Commit | Agent | Subject |", "|---|---|---|---|"]
            lines += [f"| {cell(path)} | {c.short} | {c.agent} | {cell(c.subject)} |" for path, c in findings.review]
    return "\n".join(lines) + "\n"


def json_report(rev_range: str, checked: list[Commit], merges: list[Commit], t_shas: list[str], rules: list[Rule],
                findings: Findings) -> dict:
    return {
        "range": rev_range,
        "tSha": t_shas[0] if t_shas else None,
        "tShas": t_shas,
        "passed": not findings.errors,
        "agents": agent_stats(checked),
        "commits": [{
            "sha": c.sha, "author": c.author, "subject": c.subject, "agent": c.agent, "cycles": c.cycles,
            "files": [{"path": path, "owner": owner_of(path, rules)[0]} for path in c.files],
        } for c in checked],
        "skippedMerges": [c.sha for c in merges],
        "errors": [message for _, message in findings.errors],
        "warnings": [message for _, message in findings.warnings],
        "repaired": [message for _, message in findings.notices],
        "review": [{"file": path, "commit": c.sha, "agent": c.agent, "subject": c.subject} for path, c in findings.review],
    }


def empty_range(rev_range: str, args: argparse.Namespace) -> int:
    """No commits to check (the default branch right after a merge): pass with a notice, still writing the reports."""
    message = f"no commits in range {rev_range} — nothing to check"
    summary = f"### Ownership check — passed\nrange `{rev_range}` · 0 commits checked — {message}\n"
    print(summary)
    print(f"::notice title=empty range::{message}")
    for target in filter(None, (args.summary_md, os.environ.get("GITHUB_STEP_SUMMARY"))):
        with open(target, "a", encoding="utf-8") as out:
            out.write(summary + "\n")
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as out:
            json.dump({"range": rev_range, "tSha": None, "tShas": [], "passed": True, "agents": {}, "commits": [],
                       "skippedMerges": [], "errors": [], "warnings": [], "repaired": [], "review": [],
                       "notice": message}, out, ensure_ascii=False, indent=2)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=".", help="the git repository (default: current directory)")
    parser.add_argument("--context", default=f"{PROJECT_DIR}/context.md", help="context.md with the Source Layout table (relative: inside --repo)")
    parser.add_argument("--range", help="git revision range to check (default: <merge-base of HEAD and --base>..HEAD)")
    parser.add_argument("--base", default="main", help="default branch for the default range (default: main)")
    parser.add_argument("--t-sha", action="append", default=[],
                        help="the Gate T commit: builder commits must descend from it; test changes after it are listed "
                             "(repeat for each approved Gate T amendment's T-SHA, oldest first)")
    parser.add_argument("--slice-t-sha", action="append", default=[], metavar="Sn=SHA",
                        help="a slice's Plan & Bind evidence commit (ARCH-27): a chain link; the slice's WPs must descend from it")
    parser.add_argument("--no-review-order", action="store_true",
                        help="skip check 4 (review before code); only for histories without an architecture review")
    parser.add_argument("--working", default=f"{PROJECT_DIR}/working",
                        help="cycle artifacts holding the §20.0 slice plan (relative: inside --repo)")
    parser.add_argument("--allow-unattributed", action="store_true", help="commits without an ABSD-Agent trailer are warnings, not errors")
    parser.add_argument("--strict", action="store_true", help="files no Source Layout row matches are errors, not warnings")
    parser.add_argument("--include-merges", action="store_true", help="check merge commits too (default: skip them)")
    parser.add_argument("--json", dest="json_out", help="write the result as JSON")
    parser.add_argument("--summary-md", help="write the Markdown summary to this file (also appended to $GITHUB_STEP_SUMMARY)")
    args = parser.parse_args(argv)

    for option, value in (("--range", args.range), ("--base", args.base), *(("--t-sha", sha) for sha in args.t_sha)):
        if value is not None and (not value.strip() or value.startswith("-")):
            print(f"::error::{option} must be a git revision, got '{value}'")
            return 2

    context = os.path.normpath(os.path.join(args.repo, args.context))  # an absolute --context replaces --repo
    try:
        rules = built_in_rules() + read_source_layout(context)
        rev_range = args.range or default_range(args.repo, args.base)
        commits = read_commits(args.repo, rev_range)
        if not commits:
            return empty_range(rev_range, args)
        t_shas = [resolve_commit(args.repo, sha) for sha in args.t_sha]
        slice_links = {}
        for value in args.slice_t_sha:
            name, _, sha = value.partition("=")
            if not SLICE_ID.match(name) or not sha:
                raise InputError(f"--slice-t-sha expects Sn=<sha>, got '{value}'")
            slice_links[name] = resolve_commit(args.repo, sha)
        if slice_links:
            t_shas = ordered_chain(args.repo, t_shas + [sha for sha in slice_links.values() if sha not in t_shas])
        else:
            check_chain(args.repo, t_shas)
        wp_slices = slice_of_wp(os.path.normpath(os.path.join(args.repo, args.working))) if slice_links else {}
        merges, checked = [], []
        for commit in commits:
            if commit.is_merge and not args.include_merges:
                commit.files, commit.deleted, commit.added = merge_own_files(args.repo, commit.sha)
                (checked if commit.files else merges).append(commit)
            else:
                commit.files, commit.deleted, commit.added = changed_files(args.repo, commit.sha)
                checked.append(commit)
        findings = Findings()
        check_repairs(args.repo, checked, rules, findings)
        check_attribution(checked, args.allow_unattributed, findings)
        check_ownership(checked, rules, args.strict, findings)
        check_sync_placement(commits, findings)
        if not args.no_review_order:
            check_review_order(args.repo, checked, findings)
        if t_shas:
            check_gate_t(args.repo, checked, rules, t_shas, findings, slice_links, wp_slices)
    except (OSError, InputError, GitError) as error:
        print(f"::error::{error}")
        return 2

    summary = markdown(rev_range, checked, merges, t_shas, findings)
    print(summary)
    for title, message in findings.errors:
        print(f"::error title={title}::{message}")
    for title, message in findings.warnings:
        print(f"::warning title={title}::{message}")
    for title, message in findings.notices:
        print(f"::notice title={title} repaired::{message}")
    if merges:
        print(f"::notice title=merges::{len(merges)} merge commits skipped ({', '.join(c.short for c in merges)}) — "
              "they change no file on their own; pass --include-merges to check them anyway")
    for target in filter(None, (args.summary_md, os.environ.get("GITHUB_STEP_SUMMARY"))):
        with open(target, "a", encoding="utf-8") as out:
            out.write(summary + "\n")
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as out:
            json.dump(json_report(rev_range, checked, merges, t_shas, rules, findings), out, ensure_ascii=False, indent=2)
    return 1 if findings.errors else 0


if __name__ == "__main__":
    sys.exit(main())
