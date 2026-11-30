# Kit review — 2026-11-27

Source: the owner asked for a list of ABSD's actual problems in priority order and a fix for each inside the harness
(2026-11-27). A review checked every claimed problem against the three latest benchmark run repositories (2.7.1 studio,
2.7.1 shelf, 3.0.0 shelf) and the kit, proposed one fix per problem, had a skeptic attack each fix, looked for problems
missing from the list and reconciled conflicts between the fixes. The owner then asked for every fix, each in its own
version.

## Problems, in priority order, with the fix taken

| # | Problem (evidence) | Fix | Version |
|---|---|---|---|
| 13 | Cost telemetry lost on a stopped run; its token figure mixes cache reads (2.7.1: 3.2 billion with cache reads, against a 69.6 M headline) | usage sidecar per run, fresh tokens apart from cache reads, read at every scoring | 3.1.0 |
| 14 | An unfinished run and a worse run get the same verdict; versions not comparable | INCOMPLETE separate from REGRESSION; standing reported; shelf the anchor fixture | 3.2.0 |
| 15 | Trap scores on documents, not delivery (studio scored 7/7 with nothing delivered) | "delivered" in the score; a tag needs every fixture delivered | 3.3.0 |
| 11 | One run costs too much (7–16 h; the weekly usage limit stopped 3.0.0) | smoke tier: one fixture, 40 decisions, stops at a named gate | 3.4.0 |
| 6 | The Manager re-reads a 150–260 KB cycle.md each turn (189 of 325 invocations) | cycle.md holds current state; a tool moves closed history to a log and prints status | 3.5.0 |
| 1 | The Foundation is too heavy (deploy, rollback, backup and locking drove 63–70 % of owner decisions) | Foundation = walking skeleton + test gates; deploy and backup wait for release readiness | 3.6.0 |
| 2 | Re-passes are unlimited (35 of 49 ledger rows in 3.0.0 shelf, 58 of 73 in 2.7.1 studio) | a re-entry counter in cycle_limits.py, run inside the gate command | 3.7.0 |
| 7 | The halt-to-review loop (10 halts, all blueprint gaps; 25 % of studio's tokens) | a cap on architecture re-passes per halt | 3.8.0 |
| 4 | A sign-off per small revision (41 % of the 3.0.0 run) | no second sign-off when a delta only applies recorded owner answers | 3.9.0 |
| 5 | Empty owner questions (58–74 % answered "use your recommendation") | questions tagged; operability ones take the default as a logged assumption; product ones batched | 3.10.0 |
| 8 | A blueprint change after a spent review limit had no guaranteed review | ownership_check blocks code until an Auditor review follows the latest blueprint commit | 3.11.0 |
| 10 | The simulated owner approved every round past a limit | the runner answers limit escalations "defer or park"; uncovered questions pick the option that adds nothing | 3.12.0 |
| 3 | Too much paper before code (about 79 % of 2.7.1 tokens before the first Builder run) | contract-only blueprint; internals the Builder's, logged; Minor-only reviews ride the next review | 3.13.0 |
| 9 | Nothing limits a working file (an analysis.md of 234 KB) | trace_check fails a working file above 80,000 characters | 3.14.0 |
| 12 | Plan & Bind is one giant invocation (about 220 TCs in about 55 min) | Plan apart from Bind; bind in batches of WPs; a red digest tool | 3.15.0 |
| 16 | The kit only grows (but manuals were already full at 2.4.0) | hygiene: a retired rule shrinks to one line; kit_lint refuses growth of a role's reading load | 3.16.0 |

## Corrections to the earlier figures

Owner decisions were 77 (studio 2.7.1), 34 (shelf 2.7.1) and 52 (shelf 3.0.0); the 120 cap counts Manager decisions;
studio stopped at work package 6 of 10. The Foundation list, the re-pass rule and the blueprint standard are unchanged
since 2.4.0, which finished; the runner changed in 2.6.0 (one sub-agent per role, a simulated owner), so 2.4.0 is not a
like-for-like baseline.

Outcome: ABSD 3.1.0 to 3.16.0 (LL-77).
