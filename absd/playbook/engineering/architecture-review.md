# Architecture review (Gate 2R)

Code **ARCH** (review side) with XCA-10: the checklist the Auditor applies to `architecture.md` at Gate 2R
(`arch_review.md`), on the overview and on each slice in Modes F and B (ARCH-27), and on the delta in Modes S, D
and C. The rules themselves live in
`absd/playbook/engineering/architecture.md`, except ARCH-26 to ARCH-28 (the loop's convergence, overview and slices,
review scope — below); the review procedure,
independence and severity calibration in
`absd/playbook/process/audits.md` (XCA-7) and `absd/playbook/process/audit-modes.md` (XCA-10, XCA-16). The post-build audit reads only the 2R resolution table (L1).

## Checklist

The Auditor checks each row against its rules, records each miss as an AR citing `ABSD:ARCH-n`, may raise a severity,
never lowers one (ARCH-28 changes where a late finding goes, never its severity); `arch_review.md` states `Verdict: PASS | FAIL | N/A` on a line outside any table.

| Item | Severity if missing | Rules |
|---|---|---|
| Dependency direction | Major | ARCH-1, ARCH-2 |
| Decisions honoured | Major | ARCH-7 |
| Worked-number ACs replayed through the specified algorithm, every reachable order and edge, same result | Major; Critical on money | ARCH-7, ORACLE-6 |
| Blueprint | Major | ARCH-8 |
| Reads | Major | ARCH-9 |
| Derived values | Critical on money, else Major | ARCH-3 |
| Seams & harness; TSEAM answered by kind; test tooling in Tester-owned files or listed shared sections | Major | ARCH-11, ARCH-12, GATE-7 |
| Migrations | Major | ARCH-15 |
| Error catalogue | Major | ARCH-13 |
| Access matrix | Critical | ARCH-20 |
| Threat model | Major; Critical for auth, money, personal data | ARCH-20 |
| Security review procedure part A (walk list incl. race, fetch, paths, model input; matrix; sinks; secrets; CI scanners) | Major; Critical for auth, money, personal data | XCA-16, SEC-14, SEC-15, SEC-16 |
| Entity states: one state per lifecycle, invalid combinations unconstructible | Major; Critical on money | CODE-15 |
| Security section per WP | Major | ARCH-24 |
| External facts (none left to be verified by a WP or by the Builder) | Critical | ARCH-14, ARCH-19, ARCH-26 |
| Configuration | Major | ARCH-14 |
| Flags | Major | ARCH-18 |
| Concurrency, idempotency, jobs | Major; Critical on money | ARCH-16, ARCH-17 |
| Observability | Major | ARCH-21 |
| Data flows | Major | ARCH-10 |
| Work packages | Major | ARCH-24 |
| YAGNI vs correctness; every operability default in its OPS scope specified or user-waived | Major; Critical on money or access | ARCH-5, ARCH-6 |
| N/A vs applicability | Major | STRAT-4, ARCH-22 |
| Public names of cli, http-api, library adopted verbatim from `design.md` and bound in §5.0 | Major | ARCH-25, DSN-18 |
| Profiles, ADRs, markers | Major | ARCH-22, ARCH-23, ARCH-25 |
| Round ≥ 2: each new AR tagged with its origin; fix-added mechanism named in §0.3 | Major | ARCH-26 |
| Overview: every requirement in one slice of the §20.0 plan; slice 1 a walking skeleton; contracts and cross-cutting decisions fixed; each slice ≤ 6 WPs | Major | ARCH-27 |
| Slice: inside the frozen overview (a contract change only through an overview change request) | Major | ARCH-27 |
| Round ≥ 2 and slice reviews: only the delta and what it touches; a non-Critical finding in passed, unchanged text routed to DEBT, not failing the round | — | ARCH-28 |

## Rules

**ARCH-26** — Make the Gate 2R loop converge. The Architect answers an AR with the smallest change that closes it:
narrow or remove behaviour before adding mechanism, and list each component, state, file, job or recovery path a fix
adds in §0.3 as "added mechanism". After a delta it re-reads every edited section end to end (numbering, lists,
cross-references). From round 2 the Auditor tags each new AR with its origin: `fix` (text the previous delta added),
`missed` (text an earlier round passed) or `upstream` (a changed input). When half or more of a round's new Critical
and Major ARs are `fix`, the loop is diverging: the Manager escalates at once (RULES §2), and the options include
simplifying — the Analyst narrows the requirement that drives the mechanism (for example a documented manual recovery
step instead of automatic crash recovery), recorded as a decision. A blueprint never defers an external fact's
verification to a work package or to the Builder; an unverified fact is behind a flag off everywhere, or it is an AR.
- *Why:* in the 2.7.0 benchmark one fixture failed Gate 2R five rounds running; each fix (a restore journal, then its
  recovery, then recovery of an unreadable journal) added text the next round faulted, and the cycle was parked. A
  deferred fact check passed the gate and halted the Builder (LL-75).
- *Check:* every round ≥ 2 AR row carries an origin; `cycle.md` shows an escalation with a simplify option at the
  first diverging round; §0.3 lists added mechanism per AR; no section says a fact is verified "by WP-n".
- *Applies when:* every Gate 2R with more than one round; the deferral clause at every Gate 2R.
- *Provenance:* LL-75 (ABSD 2.7.0 benchmark, 2026-11-18)

**ARCH-27** — Design overview first, then slices (divide and conquer). The Architect's *Overview* fixes, for the whole
cycle and in at most a few pages: the parts and their owners, the data model, the contracts between parts (operations,
payloads, errors, events), the cross-cutting decisions (access, time and zone, configuration, deploy, concurrency) and
the slice plan (§20.0: `| Slice | Name | Requirements | WPs | Depends on |`). Every requirement in scope sits in exactly
one slice; slice 1 is a walking skeleton through every declared interface; a slice holds at most 6 work packages. The
overview is reviewed once in full and then frozen. Each slice is then designed in *Slice* mode, just before it is
built, inside the frozen contracts; a slice that needs a contract changed raises an overview change request, which the
Manager routes as a delta of the overview. A slice that does not converge (its round limit reached, ABSD:PIPE-10) is
split into smaller slices (S2 → S2a, S2b) or deferred — never given another round of the same scope. The cycle closes
with a merge step: the whole suite, Design QA and the audit over all slices together.
- *Why:* the 2.7.1 benchmark: both fixtures wrote one blueprint for everything (deploy, rollback, backups, locking,
  every gate) and reviewed it as a whole; one ran 18 Gate 2R rounds, the other stopped after 8 with no product, and
  every Builder gap reopened the whole blueprint (LL-76).
- *Check:* §20.0 exists and every in-scope requirement is in one row; slice reviews cite only their slice and the
  frozen overview; `cycle.md` Gate ledger rows of slice rounds carry the slice id; a diverging slice is split or
  deferred.
- *Applies when:* Mode F and Mode B (Foundation); Mode S and D keep one slice (the delta).
- *Provenance:* LL-76 (ABSD 2.7.1 benchmark, 2026-11-25)

**ARCH-28** — Bound every re-review. Round 1 of the overview reviews it in full. A later round, and every slice review,
reviews only the delta (or the slice) and the text it touches, verifies each earlier AR, and stops there. A new finding
in text an earlier round passed and the delta left unchanged keeps its severity (XCA-7), but unless it is Critical it
does not fail this round: its AR row's Status reads `resolved — routed to DEBT-n (ARCH-28)` and the Manager records
the DEBT row (or a DEF) for a later cycle. A finding records a failure a user, the data or the money would meet, with
the trigger — not a preference. Each review keeps `arch_review.md` for the current one (its verdict line first) and
moves the previous review into a part `arch_review/NN-<scope>.md`, so Gate 3 reads the latest verdict and every AR's
resolution. No test binding and no code on a blueprint change no review followed: `ownership_check.py` fails a Tester
or Builder product commit whose latest architect commit before it has no auditor `arch_review` commit after it — so
an overview change after a spent limit is reviewed at the latest in the next slice's review, before its code.
- *Why:* an adversarial reviewer on the strongest model finds another issue in any large document; unbounded
  re-reviews kept the 2.7.1 loops open without reaching the build (LL-76). In 3.0.0 two overview changes after the
  spent limit had no guaranteed review (LL-77).
- *Check:* every round ≥ 2 AR cites a changed section or is Minor/Critical with the reason; each AR names a trigger and
  an outcome.
- *Applies when:* every Gate 2R round after the first, and every slice review.
- *Provenance:* LL-76 (ABSD 2.7.1 benchmark, 2026-11-25); LL-77 (kit review, 2026-11-27: review before code)
