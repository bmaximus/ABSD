# Proposal: benchmark 3.22.0 speed findings (2026-11-30)

Source: ABSD kit owner, from the 3.22.0 full benchmark run on the shelf fixture.

1. Mutation testing dominated the cycle. Each slice's Verify ran the whole changed-in-cycle mutation set again and took
   1–2 h, against about 30 min for the Builder. With an owner directive to mutate only the files a slice changed (one
   full run at the Audit), the feature cycle's Verify took about 1 h with the same survivor gate.
   Proposal: make that the default in GATE-5.
2. The coverage tool's raw output directory grew by about 1.5 GB every 30 min and was never cleared; the run had to be
   cleaned by hand to keep the container's temporary space under its limit.
   Proposal: TCQ-9 requires coverage and mutation tools' raw output to be cleared before each run and after its report.
