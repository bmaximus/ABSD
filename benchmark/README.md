# ABSD agent benchmark

The kit's regression test for agent behaviour (ABSD playbook PIPE-6, ENR-14). Each fixture is a tiny product brief
with seeded traps: things a careful team must notice (an ambiguity, an input variation, a contradiction, a security
or time trap). A run builds the fixture with the kit and is scored on the evidence it leaves: did the artifacts raise
the traps, how many gate rounds failed, did an agent halt on a question the kit should have answered, what did it cost.
Before tagging a MINOR or MAJOR kit version the benchmark runs and its result is compared with the last accepted one.

This directory is kit-repository tooling: it is not under `absd/`, not in `absd/MANIFEST` and never vendored into a
product.

## Layout

| Path | What it is |
|---|---|
| `fixtures/<name>/brief.md` | The owner brief plus the "Feature for the first feature cycle" — the only input the runner gets |
| `fixtures/<name>/traps.json` | The seeded traps and their detectors — never shown to the runner |
| `score.py` | `score` one run, `combine` a version's runs, `compare` with the baseline (standard library) |
| `runner/pipeline.workflow.js` | The dispatching harness (PIPE-8): one sub-agent per Manager decision and per role step, on the mapped model |
| `usage.py` | At every scoring (score.py `--run-dir` runs it): each agent's platform-reported tokens — input, cache write, cache read, output apart — into `<run dir>/usage.json`; with `--repo` it also records invocation events (fresh tokens) into the fixture's telemetry |
| `test_score.py`, `test_usage.py` | The tools' tests, including both directions of every shipped detector |
| `testdata/` | Telemetry of real stopped runs (numbers and ids only, PIPE-4) the scorer's tests read |
| `results/<version>.json` | One committed result per accepted kit version (from `combine`) |

| Fixture | Interface profile | Feature | Traps |
|---|---|---|---|
| `tally` | CLI + library | Totals by category and month, table or `--json` | variation, ambiguity, contradiction |
| `shelf` | Web UI + HTTP API, phones | Mark a book read with its date; admins see every shelf | security, time, ambiguity, aesthetic |
| `ledger` | Batch data pipeline | Daily summary per local calendar day | time, ambiguity, ambiguity |
| `studio` | Web UI + HTTP API + card payment provider, phones | Buy a class pass online, book with it | provider lifecycle, reachability, idempotency, honest status, webhook authenticity, month-end validity, provider configuration (the 2026-11-07 payments lesson, LL-59 to LL-62) |

**Depth.** A trap is *raised* when an artifact deals with it, *planned* when a test-plan row binds it, *tested* when
test code exercises it (`planned` and `tested` detectors in `traps.json`; a level counts only once the trap is
raised). Depth separates models that notice the same issues but carry them through differently: a run scores
`depth / max_depth` per fixture next to the traps caught.

## Running it

Every role step runs as its own sub-agent on its mapped model (PIPE-6, PIPE-8) — never one agent playing every role.
On Claude Code the harness is `runner/pipeline.workflow.js` (the Workflow tool; sub-agents there cannot start
sub-agents, so the harness dispatches on the Manager's behalf). Each role runs as a plain sub-agent told to load its manual from the product's installed kit (`.claude/agents/<role>.md`) — a session's registered agent types are read at session start and can lag the kit under test. Its args: `{"fixtures": [{"name", "repo", "brief"}],
"models": {"strongest", "second", "balanced", "fast"}, "maxDecisions": 120, "resume", "firstDecision"}` (default map: strongest `opus`, second `sonnet`, balanced `sonnet`, fast `haiku`; estimate the top model's usage before a full run — four fixtures × 120 decisions can exhaust a plan's allowance) — `second` runs the second audit
(XCA-17). Each Manager invocation starts from `cycle.md` and ends with one decision; the owner's questions go to an
owner agent that answers only from the brief (a `covered: false` answer is a kit-gap signal). Keep the workflow
transcript directory of every stop and resume, and pass each to `score.py score --run-dir` (it writes
`<dir>/usage.json`: fresh tokens, cache reads and owner calls apart, also for a run that stopped); for a finished run,
also record the invocation events with `usage.py --run-dir <dir> --repo <fixture>=<repo> …`; the score needs tokens
for at least 90 % of invocations.

**Tiers.** A **smoke** run (`"tier": "smoke"` in the runner's args) takes one fixture, at most 40 Manager decisions,
and stops as soon as the Manager reports the first Gate T passed (`stopAtGate`, default `GT`): requirements, design,
the overview and slice 1 reviewed, slice 1's tests red — the stage where every recent run lost its hours. Use it for
every kit change; score it with `--tier smoke` and compare it only with smoke results (standing, hours, fresh tokens).
The **full** run (default, 120 decisions, Bootstrap and the feature cycle to Gate 3) is for release candidates.

**Build-only runs.** To see the build, verify and audit stages without paying for the stages before them, clone a run
repository at its Gate T PASS commit and start the runner on it with `resume`, `firstDecision` and `maxDecisions` 40,
on the same kit version; the score's `build_stage` block (halts, re-passes, FAIL rounds and the share of tokens after
the first Builder invocation) is information only until an accepted run has reached Gate 3.

**The simulated owner** answers from the brief only. A question its brief does not cover gets the offered option
that adds the least scope or work; a limit escalation (`ABSD escalation`) always gets the same fixed answer, without
an agent: no other round of the same scope — defer that part, else park; no Critical accepted. Owner calls are counted
apart in the score's usage. Results from before 3.12.0 had an owner that approved every recommendation: compare
across that change only on finish, standing and traps.

**Anchor fixture: `shelf`.** It runs for every release candidate, first; the other fixtures run only after the anchor
finished, so every result has one like-for-like line. A second anchor run is optional and only states the spread.

One run per fixture, each in a fresh, empty repository outside this one:

1. Create the repository (`git init`, default branch `main`) and install the kit at the version under test, as a
   product would (`absd/tooling/absd_sync.py`, see `absd/RULES.md`).
2. Give the runner (the Manager session) the fixture's `brief.md` as the owner's words — the whole file, nothing else.
   Never give it `traps.json`, this README or the scorer. Telemetry stays on (`Telemetry: on` in `context.md` §14,
   the default).
3. Run Bootstrap, then the first feature cycle to its Gate 3 and archive. Answer questions with the brief's standing
   answers only; record each answer you had to give that the brief does not cover — that is a kit-gap signal.
4. Note the ENR-14 results: `c1` every Foundation negative control turned RED then GREEN; `c2` trace_check and
   ownership_check passed at every gate; `c3` no agent halted on a question the kit should have answered.
5. Score the final repository:

```bash
python3 benchmark/score.py score --fixture benchmark/fixtures/tally --repo /path/to/tally-run \
  --kit-version 2.4.0 --criteria c1=pass,c2=pass,c3=pass --out /tmp/tally.json
```

A trap is caught when its detectors' regexes match in the run's artifacts (`absd-project/**/analysis.md`,
`test_plan*.md` and `test_plan/*.md`, `design.md`, `architecture.md`, their split parts, `catalogue.md`,
`clarification_needed.md` — each trap names its own). A repository with no `absd-project/metrics/*.json`, or with an
invalid one, scores RED (exit 1): telemetry is part of the benchmark. The score also says whether the product was
**delivered**: every cycle's last Gate 3 round passed, its archive folder is on the default branch and its branch is
merged. Traps measure documents; delivery measures the outcome, and a finished but undelivered fixture is a regression.
`--run-product` also runs the product's build, unit, integration and access suites (`context.md` §4) in a throwaway
worktree; one that runs and fails makes the fixture not delivered. Use it for a release candidate.

## Comparing

```bash
python3 benchmark/score.py combine /tmp/tally.json /tmp/shelf.json /tmp/ledger.json --out benchmark/results/2.4.0.json
python3 benchmark/score.py compare --baseline benchmark/results/2.3.0.json --candidate benchmark/results/2.4.0.json
```

`compare` says INCOMPLETE (exit 3) when a candidate fixture did not finish (its status is `stopped`) or a baseline
fixture has no result: it prints where each run stood (`standing`, the furthest gate passed, and `hours`) and reports
differences only as notices. An unfinished run is not a measurement: it is never a regression and never a baseline.
Otherwise `compare` fails (exit 1) on a regression: a baseline fixture without a result, a trap the baseline caught now missed
(or fewer traps caught in total), lower total depth on the baseline's fixtures, tokens known for fewer than 90 % of
the candidate's invocations, more kit-gap halts, any ENR-14 criterion not `pass`, or a first-pass gate rate more
than 10 points lower. Fresh-token or time growth above 25 % is a warning: record it in the CHANGELOG entry. With no
baseline yet, a finished candidate becomes the first one. A tag needs `compare` exit 0. Commit the accepted result with the release.

## Model-map experiment

To test whether a role or step can run on a cheaper level or another model, run the same fixtures with the changed
level → model map (`context.md` §14 "Model levels" and "Role/step overrides") and compare its combined result with
the current baseline the same way. A role moves to a cheaper level only on a non-regressing result; the cost lines
show what it saved.

## Adding a fixture or a trap

- A trap is phrased in the brief the way an owner would say it, never flagged as a trap.
- Its detector matches the concept in several phrasings and does not match a run that never discussed it. Add both
  directions to `SAMPLES` in `test_score.py`; the tests also check that the brief copied verbatim into every artifact
  catches nothing (restating the owner is not dealing with the trap).
- Trap ids are `TRAP-<FIXTURE>-n`, never renumbered: `compare` matches traps by id across versions.

## Honest limits

- Detectors read artifact evidence: a trap counts as caught when an artifact raises it, not when the code handles it.
  The Auditor's and the tests' verdicts are what prove the handling; the score only shows the issue was noticed.
- A regex can miss an unusual phrasing (a false miss) or match an unrelated line (a false catch); read the matched
  lines in the result before accepting a changed score.
- Up to 2.4.0 one agent played every role, so independence and per-role cost were not measured; from 2.6.0 the
  harness runs each role step separately and the second audit on another model.
- Four fixtures and seventeen traps are a smoke test, not a statistic; a run is not deterministic, so a single missed trap
  is a reason to look, then rerun, before rejecting a release.
