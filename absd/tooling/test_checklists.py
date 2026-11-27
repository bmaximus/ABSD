import io
import os
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checklists  # noqa: E402

PLAYBOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "playbook")


def run(*args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = checklists.main(list(args))
    return code, out.getvalue()


class ChecklistsTests(unittest.TestCase):
    def test_every_shipped_playbook_file_has_a_checklist_and_it_is_much_shorter(self):
        code, out = run(PLAYBOOK)
        self.assertEqual(code, 0, out)
        total = sum(os.path.getsize(p) for p in checklists.files_of([PLAYBOOK]))
        self.assertLess(len(out.encode()), total / 3)          # the reading load the tool saves
        self.assertIn("ARCH-27", out)

    def test_one_rule_prints_its_full_text_and_stops_at_the_next_rule(self):
        code, out = run("--rule", "PIPE-10")
        self.assertEqual(code, 0, out)
        self.assertIn("**PIPE-10** —", out)
        self.assertIn("*Provenance:*", out)
        self.assertNotIn("**PIPE-11**", out)
        self.assertEqual(run("--rule", "PIPE-999")[0], 1)
