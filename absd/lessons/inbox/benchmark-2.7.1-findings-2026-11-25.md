# Benchmark 2.7.1 findings — 2026-11-25

Source: the kit acceptance run of ABSD 2.7.1 (fixtures studio and shelf; models strongest opus, balanced sonnet,
fast haiku; dispatching harness, one sub-agent per role step). Score: 10/11 traps caught, first-pass gate rate 77.8%,
kit-gap halts 0; against 2.4.0: REGRESSION (shelf's security trap missed, duration +74%). 377 agents, 69.6 M tokens,
16.2 h.

## Findings

1. **One blueprint for everything.** Both Foundation cycles designed the walking skeleton, every quality gate, deploy
   with rollback, backup and restore and process locking in one `architecture.md`, reviewed as a whole. shelf failed
   Gate 2R round after round (8 rounds, the loop judged diverging) and stopped with no product; studio passed only
   after 18 rounds.
2. **Limits read as prose.** ARCH-26 escalated correctly, but every escalation offered "simplify and run one more
   round"; the simulated owner's standing answer ("use your recommendation") approved each, so the 3-round limit was
   extended again and again. One question went out without a recommendation and cost a round trip.
3. **A Builder gap reopens everything.** studio's Builder halted twice (CLR-2 to CLR-6); each CLR sent the cycle back
   through the Architect, the full Gate 2R and, through the simplifications, Gate 1 and Gate UX re-passes.
4. **Owner load.** 75 owner decisions in studio's first cycle; the run ended at the 120-decision cap.

## Proposal (owner, 2026-11-26: divide and conquer — "overview of the solution, then break it into smaller pieces")

- The Architect works in two modes: an **Overview** (parts, contracts, cross-cutting decisions, a slice plan) reviewed
  once and frozen, then a **Slice** blueprint per slice, just before it is built. Slice 1 is the walking skeleton;
  one concern per slice; ≤ 6 WPs. Each slice runs its own short loop (2R on the slice → Plan & Bind → Gate T → Build →
  Verify); a merge step (Design QA ∥ Audit over all slices) closes the cycle. A slice that does not converge is split
  or deferred, never given another round.
- Re-reviews are bounded to the delta; a new finding in passed, unchanged text is Minor unless Critical.
- Limits are enforced by a tool the Manager runs before every gate round and Builder resume; at a limit only split,
  defer, accept (written) or park; a standing answer never extends a limit; every owner question carries a
  recommendation.
- Separate solution and application architect agents were considered and rejected: more handoffs and manual text
  for no independence gained; the two scopes are two modes of one Architect.

Outcome: ARCH-27, ARCH-28, PIPE-10 (LL-76), kit 3.0.0.
