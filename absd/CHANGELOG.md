# Changelog

Newest first. Every entry cites the ledger lessons (`LL-n`) and product proposals it answers. Versioning: MAJOR =
artifact structure, ids, gates or routes (with migration notes); MINOR = rules added or changed; PATCH = wording.

## 3.25.0 — 2026-12-18

Design-language profiles (owner proposal design-profiles-2026-12-18, issue #16). Ledger: LL-80.

- `absd/playbook/design/visual-craft.md`: new DSN-35. When a profile fits the brief's surface modes, at least one
  direction is built on it, and `design-system.md` §1 records the profile per surface mode (at most two per product).
  A profile sets the values the rules leave open and a closed list of catalogue exceptions; it never relaxes the
  shared core. DSN-23, DSN-25, DSN-27, DSN-31, DSN-33 and DSN-34 amended to read the chosen profile.
- `absd/playbook/design/profiles/`: README (shared core, schema, acceptance), `calm-operate` (the DSN defaults,
  accepted) and `glass-futuristic` (experimental: offered only with that label until the benchmark acceptance passes).
- `design-system.md` template §1: a profile line per surface mode. Designer manual: opens the profiles when DSN-35
  applies. Playbook README routing row.
- `kit_lint.py` check 11 and `checklists.py`: profiles are opened at their step, like procedures; they need no
  checklist and do not count in a role's reading load. Reading loads did not grow: the new text is offset by
  tightening `visual-craft.md` (the rubric's evidence column is dropped: DSN-34 already asks for an image path or
  measurement per score).
- Not done: the Glass benchmark acceptance (owner's choice, 2026-12-18), and the optional follow-ups in the proposal
  (accent-share lint for every profile, a fixed remediation order, component state choreography).

## 3.24.0 — 2026-12-18

The lessons ledger keeps one shape. Ledger: LL-72 … LL-78 (corrected).

- `absd/lessons/LEDGER.md`: LL-72 to LL-78 had 6 cells instead of the header's 8. They now carry "Why it slipped",
  a lesson before the rules, and "Rules citing it".
- `kit_lint.py` check 3: every ledger row has the header's column count (pipes inside backticks do not count).

## 3.23.2 — 2026-12-18

Records only. The 3.23.1 entry and LL-79 cite the product's verbatim problem report
kit-sync-commit-denied-2026-12-18 (#14). The proposal written alongside the fix is removed, because the report covers it.

## 3.23.1 — 2026-12-18

The printed kit-sync commit stages the kit only (problem report kit-sync-commit-denied-2026-12-18, with
acceptance-review-2026-10-25 and acceptance-fixtures-2026-10-25). Ledger: LL-79.

- `absd_sync.py` install, upgrade and migrate-v1 print `git add -- <the paths they wrote> && git status --short &&
  git commit …` instead of `git add -A …`. The old command was refused by the `git add -A` deny entry in the
  `.claude/settings.json` the install itself seeds, and swept unrelated changes, untracked secrets and build output
  into the sync commit.
- README "Start a new product": run the commit the tool prints; the example stages named paths.
- `test_absd_sync.py`: the printed command, run in a git repository with an unrelated edit, an untracked `.env` and
  build output, stages the kit, its seeds and removals, and nothing else.

## 3.23.0 — 2026-11-30

Faster verification by default (benchmark 3.22.0 speed findings; proposal benchmark-3.22.0-speed-2026-11-30). Ledger:
LL-78.

- GATE-5: mutation testing is incremental. Each slice's Verify (or each push) mutates only the production files
  changed since the previous Verify; the Audit's Verify runs once on every line changed in the cycle; the whole
  codebase still runs nightly. The survivor gate and the 100% money/time/access clause are unchanged.
- TCQ-9: coverage and mutation tools' raw output is cleared before each run and after its report is written; the
  existing temporary-directory check covers it.
- Tester manual (Verify step 6) and the `TESTING.md` template follow GATE-5.

## 3.22.0 — 2026-11-27

A stopped run says where it stood (kit review 2026-11-27, problem 14, the parts left out of 3.2.0). Ledger: LL-77.

- Benchmark runner: every result carries `standing` — the last gate the Manager reported passed — next to the stop
  reason, so a run cut off by a usage limit or the decision cap is still labelled.
- `benchmark/testdata/`: the telemetry of the stopped 2.7.1 and 3.0.0 shelf runs (numbers and ids only); the scorer's
  tests read them as stopped, standing at Gate T (2.7.1, first build after 8.1 h) and Gate 2 (3.0.0, no build).

## 3.21.0 — 2026-11-27

Delivery can be proven by running the product (kit review 2026-11-27, problem 15, the optional part left out of
3.3.0). Ledger: LL-77.

- `score.py score --run-product`: runs the first command of the build, unit, integration and access & visibility rows
  of `context.md` §4 in a throwaway worktree at HEAD (900 s each, template placeholders skipped); a command that runs
  and exits non-zero makes the fixture not delivered. Exit codes are kept in `product_commands`.

## 3.20.0 — 2026-11-27

Usage and telemetry must agree (kit review 2026-11-27, problem 13, the part left out of 3.1.0). Ledger: LL-77.

- `score.py score --run-dir`: when the telemetry records invocations but not as many as the run directories hold, the
  score is RED (exit 1) — a stop or resume was left out; a missing transcript is a warning with the share known.

## 3.19.0 — 2026-11-27

The contract-only blueprint, finished (kit review 2026-11-27, problem 3, the parts left out of 3.13.0). Ledger: LL-77.

- Tester Verify: a unit the Builder chose below the contract (`build_log.md` §9) is covered through contract-level
  tests; a coverage or mutation gap on it is the Tester's addition, never a Builder halt.
- `score.py` reports `paper_to_code`: characters of specification (analysis, design, architecture, open and archived)
  against production source (files the Source Layout gives the builder) — 2.7.1: studio 5.2, shelf 2.4.

## 3.18.0 — 2026-11-27

The lighter Foundation, finished (kit review 2026-11-27, problem 1, the parts left out of 3.6.0). Ledger: LL-77.

- OPS-3: due at release readiness; a product without a deploy platform (a local run, a versioned folder) needs one
  rehearsed manual rollback, and the busy, timeout and refusal steps are N/A; OPS-4 applies to automation on a deploy
  platform. Paid for inside `nonfunctional.md`, so no reading load grew.
- `score.py` reports `foundation_criteria`: the acceptance criteria the Foundation specified (2.7.1: studio 134,
  shelf 113; 3.0.0 shelf 122), the number the lighter Foundation should bring down.

## 3.17.0 — 2026-11-27

Owner question batches are capped (kit review 2026-11-27, problem 5, the part left out of 3.10.0). Ledger: LL-77.

- `cycle_limits.py --next ask --gate <G1|GUX|G2|G2R|GT|DQA> [--slice Sn]`: at most 2 owner question batches per gate
  and slice, counted from `cycle.md` Route rows whose Agent · mode starts with `owner`; past it the options are the
  recommended defaults as listed assumptions, deferring the product question, or park — never a third batch.
- Manager §7 logs each batch as a Route row `owner · questions` and runs the check first.

## 3.16.1 — 2026-11-27

Python 3.9 compatibility. Ledger: LL-77.

- `absd/tooling/cycle_limits.py` used `tuple[str, str] | None` annotations without `from __future__ import
  annotations`, so the tool and every test that imports it failed on Python 3.9, the oldest version kit CI runs
  (red since 3.0.0). Fixed; the whole tooling and benchmark suite now passes on 3.9 and 3.11.

## 3.16.0 — 2026-11-27

The kit stops growing (kit review 2026-11-27, problem 16). Ledger: LL-77.

- `kit_lint.py` check 11, **reading load**: per role, the characters it reads before working (RULES.md + its manual +
  the playbook files and folders it cites) may not exceed its ceiling in `absd/tooling/reading_load.json` (today:
  designer 189 k, manager 207 k, analyst 259 k, builder 263 k, architect 265 k, tester 380 k, auditor 539 k
  characters); a load 2 % under its ceiling is a warning to lower it. This release already paid for its own text.
- ENR-10 and the playbook README: a retired rule shrinks to a one-line tombstone; added text is paid for by removing
  or merging.
- Auditor: the Architecture Review reads a shorter list (architecture review, architecture, code quality, security,
  audit modes); the Audit keeps the full list, all through `checklists.py`.
- Why: the manuals were at their budgets and every fix added rules; the size was not what stopped the runs (2.4.0
  finished with full manuals), so this is hygiene: lighter from here on, never heavier.

## 3.15.0 — 2026-11-27

Plan & Bind split into small invocations (kit review 2026-11-27, problem 12). Ledger: LL-77.

- Tester: **Plan** (steps 1–3, `test_plan.md` only) and **Bind** (steps 4–7) are separate invocations; Bind runs in
  the brief's batches of at most 3 work packages' test units, each with its own commits; the evidence commit and the
  T-SHA follow the last batch. Manager route: Plan, then Bind in batches, then Gate T.
- New `absd/tooling/red_digest.py`: a short digest of a run from its JUnit XML reports — counts, then one line per TC
  with its state and the first line of its failure; `--expect red` lists every test bound before its code that passed
  anyway. Red evidence is the digest; raw reports stay in evidence for the Auditor.
- Why: one Tester invocation wrote about 220 test cases in about 55 minutes (17 % of shelf's tokens, 6.8 % of
  studio's).

## 3.14.0 — 2026-11-27

What an invocation reads is bounded (kit review 2026-11-27, problem 9). Ledger: LL-77.

- `trace_check.py`: every gate fails when a Markdown file in the working folder or its part folders (evidence and
  briefs aside) is over 80,000 characters — the 20k-token artifact budget, now checked instead of written.
- New `absd/tooling/checklists.py`: prints the Checklist section of the named playbook files (about 50 KB for the
  whole playbook instead of about 550 KB), and `--rule CODE-n` prints one rule's full text.
- RULES §9: agents read the checklists through the tool and open a rule's full text only when its item applies; the
  invocation brief tells a delta to name the exact parts to read (the Auditor and the Tester keep full reading).
- Why: the artifact budget was prose only — an analysis.md reached 234 KB — and workers loaded 190–540 KB of kit text
  per invocation.

## 3.13.0 — 2026-11-27

A contract-only blueprint (kit review 2026-11-27, problem 3). Ledger: LL-77.

- ARCH-8: the "no question for the Builder" standard applies to contracts and cross-part protocols — operations and
  signatures at a boundary, data, errors, access, configuration, dependencies, concurrency, step order another part
  relies on. Below the contract, inside a work package, the Builder decides private helpers, local names, internal
  structure and lint-level form and logs each choice in `build_log.md` §9; the blueprint dictates no code.
- Architect: identity, position and the §6.2 checklist follow (internal files need no spec of their own). Builder:
  identity, the "Missing" halt trigger is about contracts, and internal choices and lint fixes on its own internal code
  are decisions, not halts. Auditor: a 2R question counts only at a contract; L1 judges the logged internal choices;
  Minor ARs ride the next delta that is reviewed anyway, never a round of their own (the review-before-code check of
  3.11.0 still holds).
- Architecture skeleton §0.3 keeps only this delta's routed items.
- Why: about 79 % of 2.7.1's tokens went into documents before the first Builder invocation; studio's review rounds 11
  to 16 were Minor lint wording in dictated code.

## 3.12.0 — 2026-11-27

A simulated owner that pushes back (kit review 2026-11-27, problem 10). Ledger: LL-77.

- Benchmark runner: a limit escalation (`ABSD escalation`) gets one fixed answer without an agent — no other round of
  the same scope; defer the part that hit the limit, else park; no Critical accepted. A question the brief does not
  cover gets the offered option that adds the least scope or work; "use your recommendation" only when no option is
  smaller.
- README: how the owner answers; results before 3.12.0 compare with later ones only on finish, standing and traps.
- Why: the simulated owner adopted the Manager's recommendation in 85–88 % of decisions and approved every round past
  the limit (3/3 to 8/3) in 2.7.1 studio, so it never acted as a brake.

## 3.11.0 — 2026-11-27

Review before code (kit review 2026-11-27, problem 8). Ledger: LL-77.

- `ownership_check.py` check 4: a Tester or Builder commit that changes a product path must have an auditor
  `arch_review` commit between it and the last architect commit to the blueprint before it — no test binding and no
  code on a blueprint change nobody reviewed. The Tester's Facts (living docs and recordings only) may answer a
  blueprint before its review. `--no-review-order` exists for histories without an architecture review.
- ARCH-28: an overview change after a spent review limit is reviewed at the latest in the next slice's review, before
  its code.
- Both 2.7.1 run histories pass the new check.
- Why: in 3.0.0 two overview changes after the 3/3 limit were reviewed only later, by chance, in slice 1.

## 3.10.0 — 2026-11-27

Owner questions only for product decisions (kit review 2026-11-27, problem 5). Ledger: LL-77.

- `analysis.md` §12 gains a Topic column (product: scope, money, permission, time or zone, delete or retention, an
  Unknown INH, an external fact · operability: everything else) and a Recommended default.
- ELIC-19: an operability question takes its recommended default (`defaulted`, shown once at the next sign-off); a
  product question never does.
- `trace_check.py gate gate1`: every open question has a topic, and no operability question is blocking.
- Manager §7 routes worker questions by the worker's topic: settled by the brief or a D-n → cited; operability → the
  default stands; product → one numbered batch per gate with the Manager's recommendation.
- Why: 34–77 owner decisions per run, 58–74 % answered "use your recommendation"; each still triggered a delta and a
  Gate 1 re-pass.

## 3.9.0 — 2026-11-27

Less ceremony per small change (kit review 2026-11-27, problem 4). Ledger: LL-77.

- ELIC-21: the owner's sign-off is needed at the first Gate 1 of a cycle and for a later Delta with a change no recorded
  D-n stands behind; a Delta whose every change cites a recorded D-n passes Gate 1 on `gate1` alone.
- Analyst: such a Delta runs the Catalogue apply in the same invocation, as its second commit; the wording of a message
  with no behaviour change is Designer copy (a `design.md` copy key), never an owner question or AC text; an apply-only
  Delta defaults operability gaps only — product decisions (scope, money, permission, time, retention, external facts)
  stay blocking.
- Manager Gate 1 checklist follows.
- Why: Analyst and Designer delta chains took 41 % of the 3.0.0 shelf run; each wording revision cost 5–9 minutes and
  three Manager turns.

## 3.8.0 — 2026-11-27

The halt loop has a limit (kit review 2026-11-27, problem 7). Ledger: LL-77.

- `cycle_limits.py --next halt-delta`: a Builder halt gets at most 2 Architect repairs; a gap two repairs did not
  close is split, deferred, accepted in writing or parked. Manager §7 runs it before each blueprint repair; PIPE-10.
- `score.py`: a `build_stage` block — Builder invocations, halts, gate re-passes and FAIL rounds after the first
  Builder invocation, and its share of tokens and agent time (2.7.1 studio: 3 halts, 24.9 % of tokens), information
  only until an accepted run reaches Gate 3. README: build-only runs from a run's Gate T commit.
- Why: 10 halts were observed, all blueprint gaps; the halt-to-review loop took 25 % of studio's tokens and ended both
  2.7.1 runs.

## 3.7.0 — 2026-11-27

Re-passes and re-entries count (kit review 2026-11-27, problem 2). Ledger: LL-77.

- `cycle_limits.py`: a re-pass row that FAILs counts as a round (one that passes counts nothing); each Analyst or
  Designer delta or apply logged after a later stage started is a re-entry, 6 per artifact per cycle
  (`--next analyst-delta | designer-delta`); past the limit G1 or GUX is refused too. Options: one batched delta with
  one sign-off, defer, written acceptance, park.
- `trace_check.py`: gate1, gate-ux, gate2 and gateT also fail when `cycle_limits.py` refuses the round (gate2 now takes
  `--slice` for the slice's counter), so the limit holds even when nobody ran the check first.
- Analyst: a Delta that applies recorded D-n answers opens no new blocking question — a further gap gets a recommended
  default as an assumption for the next owner batch. RULES §2, PIPE-10 and the Manager's limits text say so.
- `score.py` reports re-passes.
- Why: re-passes were the largest uncounted cost — 35 of 49 ledger rows in 3.0.0 shelf, 58 of 73 in 2.7.1 studio.

## 3.6.0 — 2026-11-27

A lighter Foundation (kit review 2026-11-27, problem 1; the owner's decision to implement every fix, 2026-11-27).
Ledger: LL-77.

- Foundation brief: QC-8 (deploy, rollback) and QC-15 (backup, restore) are reserved — their requirements are written
  in the first cycle that precedes a release (Mode R, DOD-8), never in the Foundation; QC-7 boots in the foreground,
  with no stop command, lock file or supervisor unless the product brief asks for one; every Foundation requirement
  keeps at most 6 criteria.
- `trace_check.py gate gate1` enforces it in a Mode B cycle (reserved criteria and longer requirements fail), unless a
  brd `Foundation scope:` line names the id with the user's D-n.
- RULES rule 8: the OPS defaults are due at release readiness; the Foundation needs only first start on empty
  infrastructure, health/version and fresh clone → running. DOD-5 row 7, the Architect's walking skeleton, the
  Builder's Foundation step and the Auditor's L7 row drop deploy, rollback and restore from the Foundation.
- `score.py` reports `hours_to_first_build` (studio on 2.7.1: 12.6 h).
- Why: deploy, rollback, backup and locking drove 63–70 % of owner decisions and 8–12.5 h before any code in the
  unfinished runs.

## 3.5.0 — 2026-11-27

The Manager's state kept small (kit review 2026-11-27, problem 6). Ledger: LL-77.

- New `absd/tooling/cycle_log.py`: `compact` moves closed history (done route rows, all but the last 3 gate rounds and
  invocations, closed pending routes, all but the last 5 decisions) to `absd-project/working/cycle_log.md`; `status`
  prints the Resume point, the counters, the open routes and the last route rows; `check` fails above 30,000
  characters or on a table row above 600. On a copy of the 3.0.0 shelf run, `cycle.md` went from 152 KB to 31 KB with
  the counters unchanged.
- `cycle_limits.py` reads the moved ledger and invocation rows back from `cycle_log.md`, so compaction never resets
  a limit.
- PIPE-11 (new); Manager: each turn starts from `cycle_log.py status`, compact and check after every logged reply;
  cycle skeleton note; the benchmark runner's Manager prompt starts from the status.

## 3.4.0 — 2026-11-27

A smoke tier for every kit change (kit review 2026-11-27, problem 11). Ledger: LL-77.

- Runner: `"tier": "smoke"` runs one fixture within 40 Manager decisions and stops when the Manager reports the named
  gate passed (`stopAtGate`, default the first Gate T); the Manager's decision schema gains `gate_passed`. Full runs
  (default, 120 decisions, to Gate 3) are for release candidates.
- `score.py score --tier smoke`; `combine` and `compare` refuse mixing tiers; a smoke comparison reports standing,
  hours and fresh tokens and warns when the hours grow more than 25 %; a smoke run is never INCOMPLETE.
- PIPE-6: every kit change gets a smoke run; a release still needs the full benchmark, now also failing on an
  unfinished or undelivered fixture.

## 3.3.0 — 2026-11-27

The score measures delivery (kit review 2026-11-27, problem 15). Ledger: LL-77.

- `score.py score` adds `delivered`: every cycle's last Gate 3 round is PASS, its archive folder is on the default
  branch, its branch is merged, and the run has a feature cycle after the Bootstrap; `why_not` names each gap. Nothing
  is executed.
- `compare`: a finished but undelivered fixture is a regression; totals count `fixtures_delivered`.
- ENR-14: a tag needs every fixture delivered. Re-scoring the existing runs gives 0 of 2 delivered for 2.7.1 and 0 of 1
  for 3.0.0 (studio had scored 7 of 7 traps with nothing delivered).

## 3.2.0 — 2026-11-27

Comparable benchmark verdicts (kit review 2026-11-27, problem 14). Ledger: LL-77.

- `score.py score` reports `status` (finished only when every cycle's last Gate 3 round passed and the run has a
  Bootstrap and a feature cycle), `standing` (the furthest gate the last cycle passed) and `hours` (by timestamp).
- `score.py compare` exits 3 **INCOMPLETE** when a candidate fixture did not finish or a baseline fixture is absent:
  where each run stood is printed and differences are notices. An unfinished run is never a regression and never a
  baseline. Results without a status (before 3.2.0) count as finished.
- ENR-14 and `benchmark/README.md`: `shelf` is the anchor fixture, run first for every candidate; the others only
  after it finished; a tag needs `compare` exit 0.

## 3.1.0 — 2026-11-27

Benchmark cost you can trust (kit review 2026-11-27, proposal kit-review-2026-11-27, problem 13). Ledger: LL-77.

- `benchmark/usage.py` splits each agent's platform-reported usage into input, cache write, cache read and output and
  writes `<run dir>/usage.json` (owner answers flagged), also for a run that stopped mid-write. Invocation events now
  carry fresh tokens (input + cache write + output); cache reads are kept apart.
- `benchmark/score.py score --run-dir` (repeat per stop and resume) reads the sidecar: fresh tokens, cache reads and
  owner calls apart. `compare` warns on fresh-token growth only, and says "tokens not comparable" when a side has no
  sidecar (results up to 2.7.1 mixed cache reads in).
- Tooling-only and benchmark-only; MINOR because the scoring of a kit release changes.

## 3.0.0 — 2026-11-26

Divide and conquer, from the 2.7.1 benchmark run (proposal benchmark-2.7.1-findings-2026-11-25). Ledger: LL-76.

- **Overview first, then slices (ARCH-27, new)**: the Architect writes a short overview — parts, data model,
  contracts, cross-cutting decisions and a §20.0 slice plan (S1 the walking skeleton; one concern and ≤ 6 WPs per
  slice) — reviewed once and frozen; each slice then gets its own blueprint, Gate 2R, Plan & Bind, Gate T, Build and
  Verify, in plan order; Design QA ∥ Audit over all slices closes the cycle. A slice that does not converge is split
  (S2 → S2a, S2b) or deferred, never given another round. Foundation steps 4–7 follow the same loop; deploy, backup
  and similar capabilities get slices of their own.
- **Bounded re-reviews (ARCH-28, new)**: after round 1 the Auditor reviews only the delta or the slice; a new finding
  in passed, unchanged text is Minor unless Critical; each AR names a trigger and an outcome.
- **Limits enforced by a tool (PIPE-10, new)**: `absd/tooling/cycle_limits.py check` before every gate round and
  Builder resume; 3 FAIL rounds per gate and slice, 8 per cycle, 3 halts; at a limit only split, defer, written
  acceptance or park; a standing answer never extends a limit; every owner question carries a recommendation, batched
  per gate.
- **Narrow Builder gaps**: a blueprint CLR goes to a delta of the halted slice and a review of that delta only; Gate 1
  and Gate UX re-pass only when their artifact changes.
- Tooling: `trace_check.py` gate2 checks that every requirement sits in exactly one slice row; gateT `--slice Sn`
  defers ids due at a later slice (an id several slices name is due at the last); `deferred` excludes an id like
  `removed`. `ownership_check.py --slice-t-sha Sn=<sha>`: each slice's T-SHA is a chain link, its WPs must descend
  from it, its binding commits are not changes after Gate T. `traceability_report.py` shows a `deferred` catalogue
  requirement without a test as deferred, not untested. `metrics.py` gate events and `score.py` key rounds by slice.
- Builder passes are counted per slice (3 each); a late non-Critical 2R finding in passed text keeps its severity and
  goes to DEBT instead of failing the round; each review moves the previous one into an `arch_review/` part. Skeletons: architecture §20.0 slice plan; cycle.md gate cells carry the
  slice (`G2R·S2`).
- Migration: a cycle in flight keeps its route; the next cycle starts with an overview. A product's existing
  `architecture.md` without §20.0 reads as one slice.
- MAJOR: the Mode F and B routes and the gate structure change.
- Kit acceptance: 2.7.1 scored REGRESSION against 2.4.0 (benchmark/results/2.7.1.json); 3.0.0 is tagged only after
  its own run (ENR-14).

## 2.7.1 — 2026-11-18

Fixes from the 2.7.0 benchmark run (proposal benchmark-2.7.0-findings-2026-11-18). Ledger: LL-75.

- **Gate 2R converges (ARCH-26, new)**: the Architect answers an AR with the smallest change, narrows behaviour before
  adding mechanism, lists added mechanism in §0.3 and re-reads every edited section whole; from round 2 the Auditor
  tags each new AR `fix`, `missed` or `upstream`; when half or more of the new Critical/Major ARs are `fix`, the
  Manager escalates at once with a simplify option. A blueprint never defers an external fact's verification to a
  work package; the 2R checklist adds a replay of worked-number ACs through the specified algorithms.
- **Disagreeing sources block (ORACLE-7, amended)**: a disagreement on any reachable input is a blocking spec defect;
  the Tester never binds only the inputs where the sources agree.
- **Agents' temporary files (PIPE-9, new)**: every script an agent runs keeps temporary files in one per-invocation
  directory removed before replying; replies end with a `Temp:` line (invocation brief).
- Version: 2.7.1 at the owner's request; strictly these are rule changes (MINOR).
- Kit acceptance run: the 2.7.0 run stopped unfinished; a rerun on 2.7.1 is due before tagging (ENR-14).

## 2.7.0 — 2026-11-16

The owner's design rules (proposal owner-design-rules-2026-11-16). Ledger: LL-74.

- **Directions before screens (DSN-23)**: in a Foundation cycle or a redesign the Designer offers two or three
  clearly different directions (mood, real references, type pairing, palette, signature) with a recommendation; the
  owner picks at Gate UX; `design-system.md` §1 records the pick.
- **Generic looks (DSN-25)**: the catalogue adds a library's default theme or raw palette shipped as the design, the
  template page stack, icon-in-square cards, vanity stats and invented testimonials, filler copy, generic button
  labels and placeholder data.
- **Type (DSN-26)**: every font covers the product's scripts (checked, not assumed); default faces need a reason;
  at most three weights.
- **Critique rounds (DSN-34)**: each Design QA lists the five weakest things seen; new primary screens get a second
  round.
- Kit acceptance run: not run for this MINOR; the 2.6.0 run is still due (ENR-14).

## 2.6.0 — 2026-11-11

Visual craft, a quick route for small owner requests, and a benchmark that can tell models apart (owner review of the
2.4.0 benchmark, proposal owner-review-benchmark-2026-11-11). Ledger: LL-70, LL-71.

- **Visual craft** (new `absd/playbook/design/visual-craft.md`, DSN-23 to DSN-34): art direction in
  `design-system.md` §1 with "category default considered → our choice" rows and a surface mode per screen; one
  signature and a logged subtraction pass; a generic-look catalogue used only with a brief reason; floors for type
  (scale ratio, reading floor, measure, tabular numerals), colour (strategy, roles, perceptual ramps, themes designed
  separately), space, depth and platform surfaces, icons, motion timing and charts; a visual lint the Tester runs over
  every gallery page (`evidence/tester/visual-lint.json`, report shape fixed by the kit); a V1–V10 visual rubric the
  Designer scores from images before reading the lint. Templates: `design-system.md` §1 art direction,
  `design_review.md` §5a. Designer, Tester and Manager (Gate UX) wired.
- **Mode Q — quick owner request** (RULES §2, PIPE-7): up to 5 user-confirmed change cards (`brd.md` §11) that change
  only copy, a design-token or style value, or documentation, ≤ 3 production files, no new requirement: catalogue
  apply → Plan & Bind → Gate T → Builder Fix → Verify → [Design QA] ∥ Audit → Gate 3. Never cut: tests before code, the
  code/test split, the independent audit. A yes at any step moves that card to Mode S or F. `cycle.md` eligibility
  questions 12–14; `trace_check` reads the cards as gate T scope and knows Mode Q's Gate 3 reports (with tests).
- **PIPE-8 dispatching harness:** where the Manager cannot start sub-agents, a harness runs exactly the worker, level
  and brief the Manager decided and records each invocation's platform-reported usage; RULES §1/§8 allow it.
- **PIPE-3 tokens:** the count the platform reports per invocation (delegation result or harness transcript), never
  estimated; the Manager records it with every invocation.
- **PIPE-6 benchmark v2:** each role step its own sub-agent on its mapped model; trap **depth** (raised → planned →
  tested); tokens known for ≥ 90 % of invocations or the run regresses; new fixture **studio** (card payments: provider
  lifecycle, reachability, idempotent fulfilment, honest status, webhook authenticity, month-end validity, provider
  configuration — LL-59 to LL-62); **TRAP-SHELF-4** aesthetic trap. `benchmark/runner/pipeline.workflow.js`,
  `benchmark/usage.py` (tests), `score.py` depth and token coverage (tests).
- Manager manual: Bootstrap and Harvest steps moved to procedures (`absd/playbook/procedures/bootstrap.md`,
  `harvest.md`; ENR-17) to make room.
- **Platform change found by the first harness run:** Claude Code now refuses a sub-agent's whole-file Write of a new
  file named `analysis.md` ("return findings as text, not report files"); every other artifact name and every Edit is
  allowed. RULES §8 "New artifact" row and the Analyst manual: copy the skeleton (`cp`), then fill it with Edit (owner
  decision, 2026-11-12).
- `absd_sync.py upgrade` next steps: restart the Manager session — agent definitions load at session start, so a
  running session keeps the old manuals (found when the benchmark harness ran registered agent types from a stale
  registry; the runner now has each role load its manual from the product's installed kit).
- **Owner authority over security loosening (SEC-17, new; LL-72)**: a weaker check, a scan exclusion or a retried
  refused action needs the owner's explicit yes quoted in D-n; "use your recommendation" never counts, and a refused
  action is never re-sent with permission stated in its brief. Manager §7 and Auditor L5 enforce it.
- **Tests that test (KatenatsioTipster proposal katenatsiotipster-2026-11-12; LL-73)**: TCQ-16 reviews outside pull
  requests' test changes before merge; GATE-16 merges outside contributions one at a time on the landing tree; GATE-11
  pins runner images; TCQ-5 keeps generated data out of the product's vocabulary; GATE-10 makes browser failures print
  their own diagnosis; Mode U's Baseline lists unadopted mandatory gates with a target cycle.
- **Tests clean up (TCQ-9 amended; LL-72)**: temporary directories, files and processes are removed in teardown, also
  after a failure; the test command fails when the temporary directory grows.
- Kit acceptance run (ENR-14 / PIPE-6), 2026-11-12: **incomplete**. The main run (tally, shelf, ledger, studio) stopped
  mid-Bootstrap — first at the top model's usage limit, then on a full disk caused by finding LL-72; the control run
  (studio on the cheap map) reached Gate 3 round 4 and found the two defects above. Scores are recorded in
  `benchmark/results/` once a run completes; tag `v2.6.0` only after a completed run (ENR-14).

## 2.5.0 — 2026-11-11

A palette may start from a curated colour-combination catalogue — as a guideline, never a rule over the brief, a
brand palette or contrast (owner request, proposal palette-catalogue-2026-11-11). Ledger: LL-69.

- **DSN-22** (`absd/playbook/design/excellence.md`): when the brief, a Decision or `design-system.md` §1 names a
  palette source, record the catalogue, combination id, why it fits and the source of screen values; map its colours
  to the anchor roles and derive neutrals, status, focus, hover, disabled and dark theme keeping their hues; meet
  contrast by changing lightness only (chroma only where the gamut forces it), log each change, mark pairs below 3:1
  area-only.
- **`absd/tooling/palette.py`** (new, with tests): `report` — WCAG contrast and use (text, large, area) for every
  pair, with OKLCH values; `fit` — moves a colour's lightness until it reaches a contrast target on a background,
  keeping its hue, and reports ΔL, ΔC and hue shift. The kit bundles no catalogue data.
- Templates: `design-system.md` §1 "Palette source" line and a §2 palette-source table; the Foundation brief lets the
  user name a palette source at step 1, used by the Designer at step 3. Designer manual cites DSN-22.
- Kit acceptance run (ENR-14 / PIPE-6): due before the `v2.5.0` tag. DSN-22 is optional and none of the benchmark
  fixtures names a palette source, so their scores are not expected to move.

## 2.4.0 — 2026-11-11

The pipeline measured: model levels per role, per-cycle telemetry, and a scored benchmark of the agents (owner request,
proposal telemetry-benchmark-models-2026-11-11). Ledger: LL-67.

- **PIPE** (new code, `absd/playbook/process/pipeline-operations.md`):
  - **PIPE-1** model levels (`strongest`, `balanced`, `fast`) per role and step, with floors no product lowers
    (architecture, Gate 2R, Plan & Bind, every audit and security review, money/permission/security WPs) and a
    level → model map in `context.md` §14; a second audit (XCA-17) runs on the strongest model that did not build.
  - **PIPE-2** the Manager passes the model per invocation and names `<level> → <model>` in the brief (new `Model`
    field); frontmatter `model:` is only the fallback. RULES §8 "Model level" row replaces the Builder-only tier.
  - **PIPE-3** `absd-project/metrics/C###.json` per cycle, written only by `absd/tooling/metrics.py record`:
    invocations, gate rounds and verdicts with finding counts and cited rules, halts, rework, negative controls,
    escapes, resumes; tokens only when the platform reports them.
  - **PIPE-4** telemetry is local, never sent, numbers/enums/ids only (the tool refuses free text and unknown keys);
    `Telemetry: off` in §14 switches it off.
  - **PIPE-5** Mode H runs `metrics.py report`: cost per step, level and model; FAIL rounds per gate; rules that catch
    most and kit rules never cited; rework and halts by cause.
  - **PIPE-6** + **ENR-14** (amended): the acceptance run is the benchmark — `benchmark/` at the kit root (fixtures
    tally, shelf, ledger with three seeded traps each; `score.py score | combine | compare`); a release must not catch
    fewer traps, halt more on kit gaps, fail a criterion or lose more than 10 points of first-pass gates; cost growth
    above 25 % is a warning here. Model-map experiments use the same comparison.
- **Tooling:** `metrics.py` (record, validate, report) with tests; `benchmark/score.py` with tests, run by CI.
- **Benchmark findings** (LL-68, proposal benchmark-2-4-0-2026-11-11):
  - **TRACE-9 / DOD-8:** a planned TC no host or CI of the pipeline can run is passed as `--deferred TC-nnnn=D-n`
    (a user Decision plus RISK, never a deleted AC): it may be missing, still fails if it fails, an unplanned one is
    `unknown`, and it must pass in the release lane before Mode R. `traceability_report.py --deferred`, with tests.
  - **ARCH-8:** each WP's lint, type and format commands name only paths that exist once it is done, and dictated code
    passes the project's own static rules (both benchmark Builder halts).
  - **Tester Verify:** the exploratory pass runs before the gate run, so its log joins commit (a).
  - **PIPE-3:** gate events take `repass` (a re-run after a decision or CLR, not a review round); invocation result
    `blocked`. `metrics.py` and `score.py` skip re-passes when counting rounds.
  - RULES §7: `D-n` is a product-scope id. `cycle.md`: Mode S eligibility is "N/A" outside Modes F and S.
  - **EXT-1:** an input the product reads and validates needs no flag when it fails closed (non-conforming input
    rejected with an alerting exit); its facts keep a RISK row and a real sample is due before Mode R.
  - **Limits:** reaching a limit (the 3rd pass, FAIL round or halt) escalates before the next one starts.
  - **Gate 1:** the ledger records `G1 approved` before catalogue apply, then PASS after `gate1` (no circular wait).
  - **trace_check gateT:** in a TC table with a Requirement column only the Requirement and Source cells count as
    coverage (an id in Inputs is not); with tests.
  - **TRACE-7:** one assertion per AC clause; a TC needing an environment feature asserts it is present (fails,
    never skips). **ELIC-10:** file inputs list encoding, byte-order mark, line ends, empty and header-only files.
    **GATE-2:** the untested-unit control plants a unit of at least `--min-lines`. Foundation brief: QC-1 only with
    principals, QC-14 only with secrets (as DOD-5). **ARCH-8:** no two WPs produce the same path.
  - **Shelf run:** GATE-13 — artifacts, reports and evidence cite a secret-shaped match by file and line, never
    quote it; stored control output is redacted. GATE-5 — a mutant's id is position range + mutator + replacement; a
    row is stale only for a unit the run mutated; child-process code gets the mutant selector, browser code
    applied-copy mutants. `absd_sync.py` install and upgrade add `absd/**/__pycache__/` to the product's `.gitignore`
    (the push lane's kit tests left the tree dirty), with tests. Architecture template §9: configuration files a WP
    creates are given in full. `metrics.py`: steps `design-system`, `catalogue-apply`, `fix`; rework causes
    `minor-routed`, `user-answer`; `resume` defined (PIPE-3). Tester: a new screen's first visual baseline is
    `pending first baseline`, not a TC-CONFLICT. Auditor re-audit cites the last clean mutation run when production
    code, mutation configuration and equivalents are unchanged. XCA-17 / PIPE-1: with one strongest model, the second
    audit is a fresh invocation of it. Manager Gate 1: an answered blocking OQ gets an Analyst delta before catalogue
    apply.
- Kit acceptance run (ENR-14 / PIPE-6), 2026-11-11, one agent playing every role, Bootstrap + one feature cycle per
  fixture, telemetry on: **9/9 seeded traps caught**, criteria c1–c3 pass on all three fixtures, kit-gap halts 0,
  negative controls 51/51 red then green, first-pass gate rate 86.1% (tally 12/12, ledger 10/12, shelf 9/12 — Gate 3
  failed rounds on mutation identity and secret citation, fixed above). First scored baseline:
  `benchmark/results/2.4.0.json`; later MINOR and MAJOR versions compare against it (PIPE-6). Findings: proposal
  `benchmark-2-4-0-2026-11-11`, LL-68.

## 2.3.0 — 2026-11-10

Fixes from the kit acceptance run (ENR-14) of 2.2.0 on three fixture products — tally (cli + library), shelf (web-ui +
http-api), ledger (data pipeline), each a Foundation plus one or two feature or defect cycles; proposal
acceptance-2-2-0-2026-11-10 (reports verbatim). Ledger: LL-66.

- **GATE-18** (new, blocker in tally, major in shelf): every agent stages only its own paths (never the whole tree) and
  runs `ownership_check --range HEAD~1..HEAD` on each new commit; a committed foreign-path change is repaired, never
  rewritten — a Manager commit restores the foreign files with `ABSD-Repair: <sha> D-<n>` after the user's decision
  (`procedures/ownership-repair.md`); all seven manuals' commit steps cite it; the settings template denies
  `git add -A/--all/-u` and `git commit -a`. RULES §5 notes that the write-time hook does not see staging.
- **ownership_check**: an empty range passes with a notice (the default branch was red after every merge); the
  `ABSD-Repair` trailer turns the repaired commit's errors into notices when the repair touches exactly its foreign
  files. **GATE-14** and the TESTING template follow.
- **traceability_report `--inherited-plan`** + **TRACE-9** (all three runs): archived plans make earlier cycles' TCs
  inherited — never unplanned or missing, still failing if they fail; the red run stays `--fail-on unknown,unplanned`.
- **trace_check**: gateT resolves earlier cycles' `SPEC:` ids through the catalogue; `open_findings` reads a `Result`
  column; the audit template's Status cell starts with its state word; push-lane gate checks run only for gates whose
  latest ledger row is PASS.
- **GATE-5 / ORACLE-14**: equivalent mutants are recorded (id, location, reason, reviewer) and the gate asserts on the
  survivor list — never on a mutation tool's exit status alone (one such gate could never fail).
- **Rounds** (RULES §2, Manager 4.13, `cycle.md` counters): a round is a review with a FAIL verdict; re-passes from
  upstream gaps, spec defects, halts or CLRs are logged, not counted; a resumed halted Build is the same pass.
- **DOD-3**, Builder, Architect: a lint/type/format finding on code the blueprint dictates may be a TC-CONFLICT; the
  Architect lists lint scopes for entry-point scripts. Test-tool versions live only in the Tester's files, so a
  security bump is a Tester change, not a Gate 2 round. **GATE-3 / DOD-2**: living docs are committed before the
  evidence run; a coverage-floor raise is recorded at Verify and applied at the next Plan & Bind.
- **Foundation and park**: the brd skeleton allows `Mode: B`, the Manager proposes the QC set and the user signs it
  off as a D-n; a parked Foundation keeps its brief's QC and ADR ids (**DOD-10**); `procedures/park.md` with a
  clean-tree check; a shared root ignore file where each agent adds its own lines; the merge commit is recorded in
  the next cycle's start commit.
- **DOD-5**: a product without a CI service runs a local gate script at each hand-off (ADR + RISK); `context.md` gains
  Deploy target and CI service rows. TESTING template: the fast suite must not abort on a later WP's collection or
  compile failure. Designer: a data pipeline's trigger surface is named in design §17.
- **SEC-8** (amended): synthetic test secrets use marked constants; evidence redacts scanner matches. Architecture
  template §12 pre-fills the secret, static, dependency and agent-configuration scan rows.
- Kit acceptance run (ENR-14), 2026-11-10, one agent playing every role (independence not exercised):

  | Fixture | Profiles | 2.2.0 run (full: Foundation + cycles) | 2.3.0 re-run (upgrade + replay of every failure) |
  |---|---|---|---|
  | tally | cli, library | FAIL: criteria 2, 3 (blocker K1, K2) | PASS: upgrade + sync check; empty-range check on the default branch passes; whole history passes; K1 replayed — the GATE-18 self-check flags the foreign file, the repair commit turns it into a notice and keeps the Manager's own file |
  | shelf | web-ui, http-api | FAIL: criterion 3 (rounds) | PASS: upgrade + sync check; empty range and whole history pass; round counting now stated |
  | ledger | data-pipeline | PASS with caveats (red run, rounds) | PASS: the C002 red run replayed on its own evidence — 2.2.0 command fails on 59 inherited TCs, the 2.3.0 command passes (59 inherited, 0 unplanned) |
  | — | native-app | not run (no emulator in the run environment) | not run |

  Criterion 1 (negative controls) passed in all three 2.2.0 runs and no gate tool's red behaviour changed. The
  2.3.0 re-run replays the failures on the fixtures' real histories; it is not a new full cycle per profile.

## 2.2.0 — 2026-11-10

Harvest from a read-only evaluation of an external agent-pipeline kit (proposal ecc-evaluation-2026-11-10, accepted:
the shortlist and the structural ideas). Ledger: LL-65.

- **Deduped first.** Already covered, no change: per-WP checkpoint for resume (WP rows, Progress line, Resume steps
  of the Builder, ARCH-24 check); `model:` already set in every manual's frontmatter (now documented, below);
  `git commit --no-verify` / `-n` already denied in the settings template, so no kit tool was added (a hook would mix
  a command check into the file-ownership hook). Gaps confirmed: RULES §6 had no proof standard for findings;
  plan-versus-diff ran only in Mode S (XCA-11); nothing on piped exit status.
- **XCA-14** (new): a finding names location, trigger, outcome and why guards miss it; security findings carry
  reachability (unreachable sink → Minor, a condition on **XCA-7**, amended); zero findings is valid, never padded.
  RULES §6 states the Evidence content.
- **XCA-15** (new): every cycle reconciles each WP's planned files, symbols, keys and dependencies with its commit.
- **XCA-16** (new): the security review procedure (`absd/playbook/procedures/security-review.md`): part A at Gate 2R
  (threat coverage, walk list incl. race, fetch, paths, model input; matrix and deny by default; sinks and secrets;
  declared CI scanners; WP security sections), part B at L5 (scanner results, threat and abuse-case TCs, parallel
  duplicate-request TCs, access completeness, reachability-graded manual pass, canaries).
- **XCA-17** (new): optional second independent audit on money or permission paths, on the user's choice.
- **SEC-7** (amended): server-side fetch and file-path rules with hostile-input sets. **SEC-14** (amended): walk list
  adds concurrent duplicate request, fetch, path and model input; a parallel-request TC per money, entitlement or
  permission change asserts one effect. **SEC-15** (new): products calling a model. **SEC-16** (new): agent
  configuration as supply chain, kit and products.
- **ELIC-23** (new): abuse cases for features touching sign-in, money, personal data, uploads, model calls or external
  input. **ARCH-24** (amended): each WP carries a security section. **CODE-15** (new): one state per lifecycle,
  invalid combinations unconstructible (Architect, 2R, L4). **CODE-16** (new): callers and data shapes found by search
  before editing an existing file. **GATE-17** (new): piped gate and test commands keep their exit status.
- **ENR-17** (new) and README "Procedures": on-demand procedure files in `absd/playbook/procedures/`, cited by their
  triggering rule at the step that needs them; RULES §9 points to them.
- RULES §8: a worker's final reply is the deliverable (nothing left pending in background work); model tier per role —
  strongest tier for judgement roles and every security review, the Builder optionally on a faster tier for mechanical
  WPs when the user records it (never money, permission or security WPs); kit default unchanged (strongest everywhere).
- Splits (ids unchanged): PRIV-1 … PRIV-8 moved to `absd/playbook/security/privacy.md`; XCA-10 … XCA-13 moved to
  `absd/playbook/process/audit-modes.md` with XCA-16 and XCA-17.
- Settings template: deny reads of secret paths (SSH, cloud and cluster credentials, `.env`, keys), pipe-to-shell and
  remote copy.
- `kit_lint`: check 10 refuses invisible and bidirectional control characters in kit Markdown and the project seeds
  (SEC-16 on the kit itself); check 1 refuses a rule defined in a procedure file (ENR-17); tests added.
- Manuals: Auditor (procedure parts A/B, XCA-14, XCA-15, XCA-17, reads `audit-modes.md`), Manager (Gate 3 finding
  proof, second audit), Architect (CODE-15, SEC-7/14/15, WP security section), Analyst (ELIC-23), Builder (CODE-16).
- Review follow-up (same version; additions these rules already required): templates — `audit.md` L1 planned-vs-actual
  table (XCA-15), L5 part B rows (XCA-16), Second audit section (XCA-17); `analysis.md` abuse-case table (ELIC-23);
  `architecture.md` §8.7 model calls (SEC-15), §8.4 SEC-15/16, §20 WP security column (ARCH-24); `arch_review.md`
  part A rows (XCA-16); `build_log.md` §1 caller table (CODE-16); `context.md` §14 Builder model tier and second-audit
  choice. Manuals cite GATE-17 and SEC-16; Auditor L4/L5 ranges reach CODE-16 and SEC-16; Tester row 21 adds ELIC-23
  and SEC-15; Manager offers XCA-17, passes the Builder tier per invocation (RULES §8 Model tier row joined to its
  table). Procedure inputs and playbook routing rows completed; README corrections.
  Copilot mirrors unchanged (they point to the manuals).
- Kit acceptance run (ENR-14): run 2026-11-10 on three fixtures; it **failed** (one blocker, majors in every run), so
  2.2.0 was never tagged. Its fixes are 2.3.0.
- **Next (planned, not in this release):** move other long situation-triggered sequences out of the manuals into
  procedures, one per release, each cited by a rule: brownfield adoption and v1 migration (Manager, Tester Baseline),
  Mode X lenses (Auditor 4.5), Gate 2R probes (Auditor 4.1 step 3), flake triage (Tester), kit upgrade (Manager Mode
  U). Target: every manual below 30 000 characters, budgets unchanged.

## 2.1.0 — 2026-11-07

Payments reported "implemented" while members could not pay (KatenatsioTipster, proposal
katenatsiotipster-2026-11-07, accepted). Ledger: LL-59 … LL-64.

- **DOD-11** (new, LL-59): a status answer names the level a capability reached — specified, built, reachable,
  verified, live — with evidence and known gaps; never a bare yes.
- **E2E-18** (new, LL-60): every user-facing capability has a journey from the role's real navigation; a capability
  only a test can open is not built.
- **EXT-6** (new, LL-61, LL-62): providers that move money, identity or messages get their whole event lifecycle
  mapped to requirements and tests, and their provider-side configuration verified read-only before release readiness.
- **GATE-16** (new, LL-63, LL-64): with several writers to the default branch, diff the tip against the release tree
  before pushing and rebuild on a moved tip; full suites after every merge or conflict resolution.
- Manuals: Analyst cites EXT-6; Manager cites GATE-16 and DOD-11 (Mode R and status answers); Auditor's Mode R rows
  add EXT-6 and E2E-18.
- Scoreboard: KatenatsioTipster 31 → 37.

## 2.0.0 — 2026-10-14

The first version built from a real product's lessons (KatenatsioTipster, ABSD 1.x: four cycles, a cross-cycle audit,
and the escaped defects and test suite that followed). Ledger: LL-1 … LL-58.

**Acceptance review fixes (LL-58, proposal acceptance-review-2026-10-25)**
- `trace_check.py gateT` passes a Mode D plan whose every DEF binds at re-bind (no TC yet) and fails a TC id defined
  twice; `traceability_report.py --plan` accepts the same re-bind-only plan and refuses duplicate TC ids.
- `coverage_gate.py` keys an unqualified class name (Go's `-` and receiver types, grcov's file stems) by its file and
  resolves Cobertura file names against the report's `<source>` roots, so per-package monorepo reports stay distinct
  (GATE-2).
- The tools never write `__pycache__` into the kit and never load bytecode the manifest does not cover; manifest
  hashes read CRLF as LF (Git for Windows' `core.autocrlf`).
- `ownership_check.py` checks a merge that carries changes of its own (conflict resolution, evil merge) and rejects a
  kit-sync commit inside a cycle; a kit sync may complete `.claude/settings.json` and `CLAUDE.md` and write the
  upgrade's local-edits record.
- `absd_sync.py install` completes an existing `.claude/settings.json` (agent, permission rules, ownership hook) and
  `CLAUDE.md` (imports) instead of silently keeping them; `upgrade` refuses while any `absd/C###-*` branch holds an
  IN-PROGRESS cycle, names seeds whose template changed, and orders its steps so the kit-sync commit comes first.
- The settings template denies force-push and amend variants (`git push * --force*`, `+refspec`, `--amend`, rebase).
- The Manager's session start finds an in-progress cycle on its branch from the default branch.

**Structure (MAJOR)**
- The kit moves into `absd/` (vendored, read-only in products, replaced on upgrade, hash-listed in `absd/MANIFEST`);
  product state moves into `absd-project/` (living `context.md`, `catalogue.md`, `design-system.md`, `lessons.md`,
  plus `working/` and `archive/`). Source code lives where `context.md` says, never in the kit (LL-28).
- `absd/RULES.md` is the canonical rule set; product `CLAUDE.md` imports it. This repository's `CLAUDE.md` becomes a
  maintainer guide.
- Requirement ids are permanent product ids (`AREA-n`, `AREA-NF-n`, `AREA-BR-n`, criteria `AREA-n.ACn`) kept in a
  living catalogue; test case ids are flat `TC-nnnn` with level and purpose as attributes.

**New agent: Tester** — owns every test and test asset; derives expected values from the specification and commits
executable tests that fail *before* the Builder starts (Plan & Bind); verifies after the build with coverage,
traceability, mutation, flake, accessibility and contract gates, a screenshot gallery and an exploratory pass
(LL-27, LL-29, LL-45).

**New gates and routes**
- Gate 2R: independent architecture review by the Auditor before any code (LL-42, LL-44).
- Gate T: test-plan coverage, red evidence and T-SHA before any code (LL-29, LL-45).
- Design QA: the Designer reviews the rendered product (LL-19, LL-52).
- Modes S (small change), D (defect, batchable), C (change request), X (cross-cycle audit), R (release readiness),
  H (harvest), U (upgrade), P (park) next to F (feature) and B (bootstrap/adopt incl. v1 migration) (LL-21, LL-27).
- Git protocol: a branch per cycle, a commit per hand-off with `ABSD-Agent`/`ABSD-Cycle` trailers, work packages,
  resume briefs; the Manager never writes another agent's artifact or code (LL-26, LL-46).

**New rules (playbook, all with provenance):** testing (STRAT, VAR, ORACLE, ACCESS, INTEG, FAKE, EXT, E2E, TRACE,
GATE, ESC, EXPL, A11Y, PERF, RESIL, VIS, OPS, TCQ), design (DSN, LOC), engineering (ARCH, CODE), security (SEC,
PRIV), process (ELIC, DOD, XCA, ENR). Twelve quality laws Q1–Q12 in RULES.md.

**New tooling (stdlib only, each with tests and mutation-probed):** `coverage_gate.py`, `traceability_report.py`,
`trace_check.py`, `ownership_check.py`, `ownership_hook.py`, `absd_sync.py`, `kit_lint.py`.

**Hardened by three adversarial reviews before release (LL-55 dry run, LL-56 profiles/defect route/v1 migration,
LL-57 testing):**
- Evidence is valid for a *product SHA* (the last commit outside `absd-project/`), so pipeline commits never invalidate
  it; merge needs CI green at the Gate 3 product SHA; plan gates apply only while a cycle is active (archive no longer
  deadlocks CI).
- Plan & Bind commits tests, runs them, then commits the red evidence — that commit is T-SHA; amendments and re-binds
  extend a T-SHA chain (`ownership_check.py --t-sha` repeats). Red tests are isolated per work package, so compiled
  stacks keep building.
- New Tester modes: *Facts* (verify a new external system after Gate 1, before design) and *Log* (fill the
  escaped-defects Lesson cells after Harvest). Mode D: containment first for a live Critical, an external-fact root
  cause class, a classification Gate T, Design QA when a visual surface changes, a defect backlog in `context.md`.
- The user installs and commits the kit (`ABSD-Sync` trailer); the Manager detects Bootstrap from the unfilled frame;
  `migrate-v1` parks an in-flight v1 cycle; kit-sync commits and the agent configuration (`.claude/`, `CLAUDE.md`,
  Copilot instructions) are protected by the ownership tools.
- Gates read what they claim: gateT counts ids only in TC rows, resolves every oracle source, fails on open blocking
  spec defects and reads `brd.md`/`defect.md` scopes; gate3 needs each report's verdict line; every missing coverage or
  JUnit report is RED; per-layer coverage floors; stale allowlist entries can fail; only compiler-generated types fold.
- Profiles: operability defaults scoped by *Applies when*, a design rubric per profile, the Designer names the public
  surface of cli/http-api/library, golden datasets come from the Analyst's example tables.
- New rules: STRAT-13 component tests; VAR-21..25 (caches, ranges, update semantics, overrides vs recomputation,
  source and channel parity); PERF-4 load and soak; COMPAT-1..3 interface compatibility (new code `COMPAT`); FAKE-13
  model-backed features; RESIL-4 owned-dependency failures; ELIC-22 money movements.
- Artifact skeletons move from the manuals to `absd/templates/artifacts/`; the playbook splits into
  `variation-catalogue.md`, `load-and-compatibility.md`, `external-facts.md`, `end-to-end-profiles.md`,
  `ci-and-release-gates.md`, `design/rubric-and-qa.md` and `engineering/architecture-review.md` (ids unchanged).

**Migration from 1.x:** `absd_sync.py migrate-v1` moves `context.md` and the archive into `absd-project/`; then
`absd_sync.py install`; the Manager restructures `context.md` to the v2 sections and runs a Foundation-delta cycle.
