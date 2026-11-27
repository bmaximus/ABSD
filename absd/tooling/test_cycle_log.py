import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cycle_limits  # noqa: E402
import cycle_log  # noqa: E402


def cycle(route=(), ledger=(), invocations=(), pending=(), decisions=()):
    text = ["# Cycle C001 — shelf", "Cycle: C001 | Mode: B | Status: IN-PROGRESS | Date: 2026-11-27", "",
            "## Route", "| Step | Agent · mode | Gate | Status |", "|---|---|---|---|"]
    text += [f"| {n} | {a} | {g} | {st} |" for n, (a, g, st) in enumerate(route, 1)]
    text += ["", "## Gate ledger", "| Gate | Round | Verdict | Product SHA | Date | trace_check invocation | Notes |",
             "|---|---|---|---|---|---|---|"]
    text += [f"| {g} | {r} | {v} | abc | 2026-11-27 | x | |" for g, r, v in ledger]
    text += ["", "## Counters", "- see cycle_limits", "", "## Invocation log",
             "| # | Time | Agent | Mode | Brief summary | Reply status | Commit |", "|---|---|---|---|---|---|---|"]
    text += [f"| {n} | 10:00 | {a} | {m} | b | {st} | c |" for n, (a, m, st) in enumerate(invocations, 1)]
    text += ["", "## Resume point", "- Next action: brief the architect", "- In flight: none", "",
             "## Pending routes", "| Item | Owner | Route | Status |", "|---|---|---|---|"]
    text += [f"| {i} | analyst | delta | {st} |" for i, st in pending]
    text += ["", "## Decisions (process)"] + [f"- 2026-11-27 — decision {d} — manager" for d in decisions]
    text += ["", "## Close", "| Row | Holds | Evidence |", "|---|---|---|", ""]
    return "\n".join(text)


class CycleLogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "cycle.md")
        self.log = os.path.join(self.tmp.name, "cycle_log.md")

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cycle_log.main([*args, "--cycle", self.path])
        return code, out.getvalue()

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_compact_moves_closed_history_and_keeps_the_recent_rows(self):
        self.write(cycle(route=[("analyst", "G1", "done")] * 6 + [("architect", "G2", "running")],
                         ledger=[("G1", "1", "PASS")] * 2 + [("G2R", "1", "FAIL"), ("G2R", "2", "FAIL"), ("G2", "3", "PASS")],
                         invocations=[("analyst", "Analyze", "COMPLETE")] * 5 + [("architect", "Overview", "")],
                         pending=[("AR-1", "resolved — 7d4"), ("AR-2", "open")],
                         decisions=range(1, 9)))
        code, out = self.run_tool("compact")
        self.assertEqual(code, 0, out)
        now, log = self.read(self.path), self.read(self.log)
        self.assertEqual(now.count("| analyst | G1 | done |"), 2)     # 6 done: the last 3 route rows stay
        self.assertIn("| architect | G2 | running |", now)
        self.assertEqual(log.count("| analyst | G1 | done |"), 4)
        self.assertIn("| AR-2 | analyst | delta | open |", now)
        self.assertIn("| AR-1 | analyst | delta | resolved — 7d4 |", log)
        self.assertEqual(sum(1 for line in now.splitlines() if line.startswith("- 2026-11-27 — decision")), 5)
        self.assertIn("- Next action: brief the architect", now)
        before = cycle_limits.status_of(self.path)
        self.assertIn("G2·2R 2/3", before)                        # FAIL rows moved to the log still count
        self.assertEqual(self.run_tool("compact")[1].split(":")[1].strip().split()[0], "0")   # idempotent

    def test_status_prints_the_resume_point_counters_and_open_routes(self):
        self.write(cycle(ledger=[("G1", "1", "FAIL")], pending=[("AR-1", "closed"), ("AR-2", "open")],
                         route=[("analyst", "G1", "done")]))
        code, out = self.run_tool("status")
        self.assertEqual(code, 0)
        self.assertIn("- Next action: brief the architect", out)
        self.assertIn("G1 1/3", out)
        self.assertIn("| AR-2 |", out)
        self.assertNotIn("| AR-1 |", out)

    def test_check_fails_on_size_and_on_long_rows(self):
        self.write(cycle(ledger=[("G1", "1", "PASS")]))
        self.assertEqual(self.run_tool("check")[0], 0)
        self.write(cycle(ledger=[("G1", "1", "PASS " + "x" * 700)]))
        code, out = self.run_tool("check")
        self.assertEqual(code, 1)
        self.assertIn("a table row of", out)
        self.write(cycle(decisions=["y" * 200] * 200))
        code, out = self.run_tool("check")
        self.assertEqual(code, 1)
        self.assertIn("over 30000", out)

    def test_a_long_cycle_compacts_to_a_fraction(self):
        self.write(cycle(route=[("tester", "GT", "done — long note " + "n" * 300)] * 60,
                         ledger=[("G2R", "1", "PASS")] * 60, invocations=[("tester", "Plan", "COMPLETE")] * 60,
                         decisions=range(60)))
        size = len(self.read(self.path))
        self.run_tool("compact")
        self.assertLess(len(self.read(self.path)), size / 5)

    def test_unreadable_input(self):
        self.assertEqual(self.run_tool("status")[0], 2)


if __name__ == "__main__":
    unittest.main()
