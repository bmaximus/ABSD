import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cycle_limits  # noqa: E402

HEAD = """# Cycle C002 — shelf
Cycle: C002 | Mode: F | Status: IN-PROGRESS | Date: 2026-11-26

## Route
| Step | Agent · mode | Gate | Status |
|---|---|---|---|
| 1 | analyst · Analyze | G1 | done |

## Gate ledger
| Gate | Round | Verdict | Product SHA | Date | trace_check invocation | Notes |
|---|---|---|---|---|---|---|
"""
INVOCATIONS = """
## Counters
- Builder passes 0/3

## Invocation log
| # | Time | Agent | Mode | Brief summary | Reply status | Commit |
|---|---|---|---|---|---|---|
"""


def ledger(*rows, invocations=()):
    lines = []
    for n, row in enumerate(rows, 1):
        gate, verdict, round_cell = (*row, n) if len(row) == 2 else row
        lines.append(f"| {gate} | {round_cell} | {verdict} | abc | 2026-11-26 | x | |\n")
    text = HEAD + "".join(lines) + INVOCATIONS
    for n, invocation in enumerate(invocations, 1):
        agent, status, mode, brief = (*invocation, "Build", "WP-1")[:4] if len(invocation) == 2 else invocation
        text += f"| {n} | 10:00 | {agent} | {mode} | {brief} | {status} | abc |\n"
    return text


class CycleLimitsTests(unittest.TestCase):
    def run_main(self, text, *args):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, "cycle.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            out = io.StringIO()
            with redirect_stdout(out):
                code = cycle_limits.main([args[0], "--cycle", path, *args[1:]])
        return code, out.getvalue()

    def test_a_fourth_round_after_three_fails_is_refused(self):
        text = ledger(("G2", "PASS"), ("G2R", "FAIL"), ("G2", "PASS (re-pass)"), ("G2R", "FAIL"), ("G2R", "FAIL"))
        code, out = self.run_main(text, "check", "--next", "G2R")
        self.assertEqual(code, 1)
        self.assertIn("REFUSED G2·2R round 4: 3/3 FAIL rounds", out)
        self.assertIn("another round of the same scope is not an option", out)

    def test_g2_and_g2r_share_one_counter_and_passes_do_not_count(self):
        text = ledger(("G2", "FAIL"), ("G2R", "FAIL"), ("G2R", "PASS"), ("G1", "FAIL"))
        code, out = self.run_main(text, "check", "--next", "G2")
        self.assertEqual(code, 0)
        self.assertIn("ALLOWED G2·2R round 3 (2/3 FAIL rounds) · cycle FAIL rounds 3/8", out)

    def test_each_slice_has_its_own_counter_and_a_split_starts_fresh(self):
        text = ledger(("G2R·S2", "FAIL"), ("G2R S2", "FAIL"), ("G2R-S2", "FAIL"), ("G2R·S1", "FAIL"))
        self.assertEqual(self.run_main(text, "check", "--next", "G2R", "--slice", "S2")[0], 1)
        self.assertEqual(self.run_main(text, "check", "--next", "G2R", "--slice", "S1")[0], 0)
        self.assertEqual(self.run_main(text, "check", "--next", "G2R", "--slice", "S2a")[0], 0)
        self.assertEqual(self.run_main(text, "check", "--next", "G2R")[0], 0)   # the whole-cycle counter is apart

    def test_the_cycle_budget_refuses_any_further_round(self):
        rows = [(f"G2R·S{n}", "FAIL") for n in range(1, 5) for _ in range(2)]
        code, out = self.run_main(ledger(*rows), "check", "--next", "GT", "--slice", "S5")
        self.assertEqual(code, 1)
        self.assertIn("the cycle spent its 8 FAIL rounds", out)

    def test_design_qa_written_out_counts_as_dqa(self):
        text = ledger(("Design QA", "FAIL"), ("Design QA", "FAIL"), ("DQA", "FAIL"))
        self.assertEqual(self.run_main(text, "check", "--next", "DQA")[0], 1)

    def test_the_third_builder_halt_refuses_a_resume(self):
        text = ledger(invocations=[("builder", "HALTED WP-2"), ("tester", "HALTED"), ("builder", "COMPLETE"),
                                   ("builder", "HALTED WP-4")])
        self.assertEqual(self.run_main(text, "check", "--next", "build")[0], 0)
        text = ledger(invocations=[("builder", "HALTED")] * 3)
        code, out = self.run_main(text, "check", "--next", "build")
        self.assertEqual(code, 1)
        self.assertIn("halts 3/3", out)

    def test_status_lists_every_counter(self):
        text = ledger(("G1", "FAIL"), ("G2R·S2", "FAIL"), invocations=[("builder", "HALTED")])
        code, out = self.run_main(text, "status")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "G1 1/3 · G2·2R·S2 1/3 · Builder passes 1/3 · cycle FAIL rounds 2/8 · halts 1/3")

    def test_builder_passes_count_per_slice_and_resumes_do_not_count(self):
        runs = [("builder", "COMPLETE", "Build", "slice S1 WP-1, WP-2"), ("builder", "HALTED", "Build S2", "WP-3"),
                ("builder", "COMPLETE", "Build S2 (Resume 1)", "WP-3"), ("builder", "COMPLETE", "Fix", "S2 TF-1"),
                ("builder", "COMPLETE", "Fix", "S2 TF-2")]
        self.assertEqual(self.run_main(ledger(invocations=runs), "check", "--next", "build-pass", "--slice", "S1")[0], 0)
        code, out = self.run_main(ledger(invocations=runs), "check", "--next", "build-pass", "--slice", "S2")
        self.assertEqual(code, 1)
        self.assertIn("REFUSED Builder pass 4 of slice S2: 3/3 passes", out)

    def test_a_failing_re_pass_counts_a_passing_one_does_not_and_a_cr_reset_clears_the_gate_counters(self):
        text = ledger(("G2R", "FAIL", "1"), ("G2R", "FAIL", "re-pass (CLR-2)"), ("G2R", "FAIL", "2"))
        self.assertEqual(self.run_main(text, "check", "--next", "G2R")[0], 1)   # a re-pass that FAILs is a round
        text = ledger(("G2R", "FAIL", "1"), ("G2R", "PASS", "re-pass (CLR-2)"), ("G2R", "FAIL", "2"))
        self.assertEqual(self.run_main(text, "check", "--next", "G2R")[0], 0)
        text = ledger(("Gate 2R", "FAIL"), ("G2R", "FAIL"), ("G2R", "FAIL"), ("CR-1 reset", "—"), ("G2R", "FAIL"))
        code, out = self.run_main(text, "check", "--next", "G2R")
        self.assertEqual(code, 0, out)
        self.assertIn("round 2 (1/3 FAIL rounds) · cycle FAIL rounds 4/8", out)

    def test_re_entries_of_the_analysis_after_a_later_stage_started_are_limited(self):
        runs = [("analyst", "COMPLETE", "Analyze", "b"), ("analyst", "COMPLETE", "Delta", "OQ answers")]   # before design
        runs += [("designer", "COMPLETE", "Design", "b")]
        runs += [("analyst", "COMPLETE", "Delta", f"design §0.2 #{n}") for n in range(5)]
        runs += [("analyst", "COMPLETE", "Catalogue apply", "rows")]
        text = ledger(invocations=runs)
        code, out = self.run_main(text, "check", "--next", "analyst-delta")
        self.assertEqual(code, 1, out)
        self.assertIn("re-entered 6 times after a later stage started (limit 6)", out)
        self.assertEqual(self.run_main(text, "check", "--next", "G1")[0], 0)     # the 6th re-entry's own gate runs
        text = ledger(invocations=runs + [("analyst", "COMPLETE", "Delta", "one more")])
        self.assertEqual(self.run_main(text, "check", "--next", "G1")[0], 1)     # a delta past the limit: gate refused
        self.assertEqual(self.run_main(text, "check", "--next", "designer-delta")[0], 0)
        self.assertIn("analyst re-entries 7/6", self.run_main(text, "status")[1])

    def test_two_architect_repairs_per_builder_halt(self):
        runs = [("builder", "HALTED CLR-2", "Build S1", "WP-2"), ("architect", "COMPLETE", "Delta", "CLR-2")]
        text = ledger(invocations=runs)
        self.assertEqual(self.run_main(text, "check", "--next", "halt-delta")[0], 0)
        text = ledger(invocations=runs + [("auditor", "COMPLETE", "Architecture Review", "delta"),
                                          ("architect", "COMPLETE", "Delta", "AR-35")])
        code, out = self.run_main(text, "check", "--next", "halt-delta")
        self.assertEqual(code, 1, out)
        self.assertIn("2/2 Architect repairs since the last Builder halt", out)
        resumed = runs + [("builder", "COMPLETE", "Build S1 (Resume 1)", "WP-2"), ("architect", "COMPLETE", "Slice", "S2")]
        self.assertEqual(self.run_main(ledger(invocations=resumed), "check", "--next", "halt-delta")[0], 0)   # no halt open

    def test_two_owner_batches_per_gate_and_slice(self):
        head = HEAD.replace("| 1 | analyst · Analyze | G1 | done |", "| 1 | analyst · Analyze | G1 | done |\n"
                            "| 2 | owner · questions OQ-1–OQ-7 | G1 | done |\n| 3 | owner · questions OQ-8 | G1 | done |\n"
                            "| 4 | owner · questions UXQ-1 | GUX | done |")
        text = head + INVOCATIONS
        code, out = self.run_main(text, "check", "--next", "ask", "--gate", "G1")
        self.assertEqual(code, 1, out)
        self.assertIn("2/2 owner question batches", out)
        self.assertEqual(self.run_main(text, "check", "--next", "ask", "--gate", "GUX")[0], 0)
        self.assertEqual(self.run_main(text, "check", "--next", "ask", "--gate", "G1", "--slice", "S1")[0], 0)
        self.assertEqual(self.run_main(text, "check", "--next", "ask")[0], 2)

    def test_a_ledger_row_naming_no_gate_is_an_error(self):
        code, out = self.run_main(ledger(("review of slice two", "FAIL")), "check", "--next", "G2R")
        self.assertEqual(code, 2)
        self.assertIn("names no gate", out)

    def test_unreadable_input_exits_2(self):
        code, out = self.run_main("# no ledger\n", "check", "--next", "G1")
        self.assertEqual(code, 2)
        self.assertIn("no '## Gate ledger' section", out)
        code, out = self.run_main(ledger(), "check", "--next", "G1", "--slice", "slice-2")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
