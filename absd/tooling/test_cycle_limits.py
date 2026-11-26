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
    text = HEAD + "".join(f"| {gate} | {n} | {verdict} | abc | 2026-11-26 | x | |\n" for n, (gate, verdict) in enumerate(rows, 1))
    text += INVOCATIONS + "".join(f"| {n} | 10:00 | {agent} | Build | WP-1 | {status} | abc |\n"
                                  for n, (agent, status) in enumerate(invocations, 1))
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
        self.assertEqual(out.strip(), "G1 1/3 · G2·2R·S2 1/3 · cycle FAIL rounds 2/8 · halts 1/3")

    def test_unreadable_input_exits_2(self):
        code, out = self.run_main("# no ledger\n", "check", "--next", "G1")
        self.assertEqual(code, 2)
        self.assertIn("no '## Gate ledger' section", out)
        code, out = self.run_main(ledger(), "check", "--next", "G1", "--slice", "slice-2")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
