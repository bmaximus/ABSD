import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red_digest  # noqa: E402

REPORT = """<?xml version="1.0"?>
<testsuite name="s">
  <testcase classname="cart" name="TC-0001 total of two items"><failure>AssertionError: 120 != 0
details on line two</failure></testcase>
  <testcase classname="cart" name="empty cart"><properties><property name="tc" value="TC-0002"/></properties></testcase>
  <testcase classname="cart" name="TC-0003 refund"><error>ImportError: no module named refund</error></testcase>
  <testcase classname="cart" name="TC-0004 later"><skipped/></testcase>
</testsuite>
"""


class RedDigestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.tmp.name, "r"))
        with open(os.path.join(self.tmp.name, "r", "junit.xml"), "w", encoding="utf-8") as f:
            f.write(REPORT)
        self.glob = os.path.join(self.tmp.name, "**", "*.xml")

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = red_digest.main(["--junit", self.glob, *args])
        return code, out.getvalue()

    def test_digest_counts_states_and_keeps_one_line_per_failure(self):
        code, out = self.run_tool("--expect", "red")
        self.assertEqual(code, 0)
        self.assertIn("4 tests — red 2 · green 1 · skipped 1", out)
        self.assertIn("| TC-0001 | red | cart › TC-0001 total of two items | AssertionError: 120 != 0 |", out)
        self.assertNotIn("details on line two", out)
        self.assertIn("Expected red: 2 not red", out)
        self.assertIn("- TC-0002 GREEN — cart › empty cart", out)    # bound before its code, yet it passed

    def test_no_report_is_an_error(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(red_digest.main(["--junit", os.path.join(self.tmp.name, "none", "*.xml")]), 2)
