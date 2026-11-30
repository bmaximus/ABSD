<!-- ABSD skeleton: copy to absd-project/working/cycle.md; keep every heading (tools read them).
     Owner: manager. Current state only (PIPE-11): `absd/tooling/cycle_log.py compact` moves closed history to
     cycle_log.md after every reply; `cycle_log.py check` keeps this file ≤ 30,000 characters and rows ≤ 600. -->
# Cycle C### — <slug>
Cycle: C### | Mode: <one letter: F/S/D/B/X/R/U/P — a CR keeps the cycle's letter> | Status: IN-PROGRESS/COMPLETE/PARKED | Date: YYYY-MM-DD
- Scale: <F | S> · Profiles in scope: <…> · ABSD version: <x.y.z> · Trigger (D/R/X/U): <… — R: the ABSD:DOD-7 trigger, e.g. re-enabling a feature contained in C###>
- Branch: `absd/C###-<slug>` · Default branch: <name, context.md §1 — ownership_check `--base`> · Start SHA: <sha>
- T-SHA chain: <first T-SHA | not yet> → <later links, see "T-SHA chain"> · G3 product SHA: <sha | not yet>
- Start checks (manager.md 6.1): kit check <green> · nightly/live <green | run triggered <date> | waiver D-n + RISK-n> ·
  Mode X due <no | ran in C###> · backlog reviewed <date>

## Mode S and Q eligibility (ABSD:ELIC-1, ABSD:PIPE-7; a yes or not sure on 1–11 → Mode F, on 12–14 → not Mode Q) — Modes F, S and Q only; any other mode: "N/A — Mode <x>"; Mode Q: one answer column per card
| # | Touches … | Answer | Reason |
|---|---|---|---|
| 1 | a principal, role or permission | <no> | <…> |
| 2 | an external integration | | |
| 3 | persistent schema or a migration | | |
| 4 | adds or removes a screen, endpoint, command or public symbol, or changes an interface contract (copy and layout on an existing screen stay eligible: Designer delta + Design QA) | | |
| 5 | money or calculation logic | | |
| 6 | date, time or zone logic | | |
| 7 | auth or session logic | | |
| 8 | delete or retention logic | | |
| 9 | a background job | | |
| 10 | a config key or feature flag | | |
| 11 | more than 10 production files | | |
| 12 | (Q) anything other than copy, a design-token or style value, or documentation | | |
| 13 | (Q) more than 3 production files, or a new requirement (not just a changed AC literal) | | |
| 14 | (Q) a new test harness, seam, fake or fixture kind | | |

## Route
| Step | Agent · mode | Gate | Status (pending / running / done / skipped — reason) |
|---|---|---|---|

## Gate ledger
| Gate (every round of a slice names it: `G2·S2`, `G2R·S2`, `GT·S2`; a Mode C re-entry at the analysis: `CR-n reset`) | Round (a FAIL verdict counts; a re-pass for an upstream gap, spec defect, halt or CLR is logged as "re-pass", not counted — RULES §2) | Verdict | Product SHA | Date | trace_check invocation | Notes (spot checks, ownership_check invocation, D-n) |
|---|---|---|---|---|---|---|

## T-SHA chain (oldest first; ownership_check takes every link: `--t-sha <first> --t-sha <next> …`)
| # | T-SHA (evidence commit) | Tests commit it ran at | Cause (Plan & Bind / Reproduce / amendment / re-bind after CLR-n, TSEAM-n or CR-n) | Date |
|---|---|---|---|---|

## gateT re-runs (after every approved amendment and every Verify; with `--external-facts <path, context.md §3>`)
| After (amendment TC-nnnn / Verify iteration n) | Product SHA | Invocation | Result | Date |
|---|---|---|---|---|

## Counters (`python3 absd/tooling/cycle_limits.py status` prints them; `check` runs before every gate round and Builder resume — ABSD:PIPE-10)
- Builder passes per slice: S1 0/3 (a resumed halted Build is the same pass) · gate rounds G1 0/3, GUX 0/3, G2·2R 0/3, GT 0/3,
  Design QA 0/3 (FAIL verdicts only; e.g. G2 FAIL → delta → G2 PASS, then a CLR re-pass → G2·2R 1/3), each per slice ·
  cycle FAIL rounds 0/8 · halts 0/3 · resumes 0/2
- Ownership repairs (GATE-18): <none | violating sha → repair sha, D-n>

## Invocation log (Design QA ∥ Audit: both rows logged and committed before either starts; their replies logged once both are in)
| # | Time | Agent | Mode | Brief summary | Reply status | Commit |
|---|---|---|---|---|---|---|

## Resume point
- Next action: <exact next step> · Waiting for: <agent reply | user answer to … | nothing>
- In flight: <agent · mode · log # | none>

## Pending routes
| Item (finding, CLR, CR, TSEAM, TC-CONFLICT, spec defect, amendment awaiting approval) | Owner | Route | Status |
|---|---|---|---|

## Amendment approvals (Gate T, ABSD:ORACLE-2)
| TC | Old → new | Reason and source | Decision (approved / rejected — why) | Date |
|---|---|---|---|---|

## Decisions (process; product decisions live in brd §9 or defect.md)
- <date> — <decision> — <who>

## Close (ABSD:DOD-2 Check order: rows 1–8 and 12 at Gate 3, 11 after Harvest, 14 after the Tester's Log, 9–10 after archive step 2, 13 into context.md §15 after the merge; ABSD:DOD-4 rows 1–6 at Gate 3, 7–8 before the archive)
| Row | Holds | Evidence (command output, CI run at the product SHA, artifact §, commit) |
|---|---|---|
