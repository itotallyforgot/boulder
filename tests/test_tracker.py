import datetime
import unittest

from test_init import FIX, VaultCase, dated

from boulder import tracker

TODAY = datetime.date.today()


def d(n):
    return str(TODAY + datetime.timedelta(days=n))


class HelpersTest(unittest.TestCase):
    def test_split_row_honors_escape(self):
        cells = tracker.split_row("| Acme | Role | Applied\\| a \\| b | x |")
        self.assertEqual(cells, ["Acme", "Role", "Applied\\| a \\| b", "x"])
        self.assertEqual(tracker.split_row(tracker.join_row(cells)), cells)

    def test_esc(self):
        self.assertEqual(tracker.esc("a | b \\| c"), "a \\| b \\| c")

    def test_frontmatter_and_set(self):
        text = "---\nstatus: draft   # draft|rendered\nlast_updated: 2020-01-01\n---\nbody\n"
        fm, body = tracker.frontmatter(text)
        self.assertEqual(fm["status"], "draft")
        self.assertEqual(body, "body\n")
        out = tracker.set_fm(text, "status", "rendered")
        self.assertIn("status: rendered   # draft|rendered", out)
        self.assertEqual(tracker.set_fm(text, "missing", "x"), text)


class LintTest(unittest.TestCase):
    def test_good_fixtures_pass(self):
        f, w = tracker.lint_tracker(dated((FIX / "records" / "tracker.md").read_text()))
        self.assertEqual(f, [])
        f, w = tracker.lint_pipeline(dated((FIX / "records" / "pipeline.md").read_text()))
        self.assertEqual(f, [])
        self.assertTrue(any("[P4]" in x and "Hooli" in x for x in w))
        self.assertTrue(any("Pass" in x and "Vandelay" in x for x in w))

    def test_bad_tracker_gates(self):
        fails, warns = tracker.lint_tracker(dated((FIX / "records" / "tracker-bad.md").read_text()))
        joined = "\n".join(fails)
        for gate, who in [("[G1]", "line"), ("[G2]", "Globex"), ("[G3]", "Initech"),
                          ("[G4]", "Hooli"), ("[G6]", "Umbrella"), ("[G3]", "Stark"), ("[G5]", "")]:
            self.assertTrue(any(x.startswith(gate) and who in x for x in fails), (gate, who, joined))
        self.assertEqual(sum("Umbrella" in x for x in fails), 2)  # owner narrative + bare-date action
        self.assertTrue(any("Vandelay" in x for x in warns))
        self.assertFalse(any("Acme" in x for x in fails))


class TrackTest(VaultCase):
    def setUp(self):
        super().setUp()
        self.records()
        self.path = self.vault / "applications" / "tracker.md"

    def test_status_swaps_token_only(self):
        before = self.path.read_text().split("\n")
        code, out, err = self.cmd(tracker, "track", "acme", "--status", "Screen")
        self.assertEqual(code, 0, out + err)
        after = self.path.read_text().split("\n")
        row = [l for l in after if l.startswith("| Acme")][0]
        cells = tracker.split_row(row)
        self.assertEqual(cells[2], "Screen\\| applied via board")
        self.assertEqual(cells[7], d(7))
        self.assertEqual(cells[8], str(TODAY))
        changed = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
        self.assertEqual(len(changed), 1)  # only the row; last_updated already today
        self.assertEqual(len(before), len(after))

    def test_terminal_and_offer_dates(self):
        self.cmd(tracker, "track", "Globex", "--status", "Offer")
        self.assertIn("| %s |" % d(3), self.path.read_text())
        self.cmd(tracker, "track", "Globex", "--status", "Withdrawn")
        row = [l for l in self.path.read_text().split("\n") if l.startswith("| Globex")][0]
        self.assertEqual(tracker.split_row(row)[7], "-")

    def test_set_prepend_append_and_escape(self):
        code, out, err = self.cmd(tracker, "track", "Example", "--set", "Owner=Ana | HR",
                                  "--prepend", "Status=call booked", "--append", "Next action=today")
        self.assertEqual(code, 0, out + err)
        row = [l for l in self.path.read_text().split("\n") if l.startswith("| Example")][0]
        cells = tracker.split_row(row)
        self.assertEqual(len(cells), 9)
        self.assertEqual(cells[5], "Ana \\| HR")
        self.assertEqual(cells[2], "Applied\\| call booked sent")
        self.assertEqual(cells[6], "Nudge today")

    def test_set_status_refused(self):
        code, _, err = self.cmd(tracker, "track", "Acme", "--set", "Status=Offer")
        self.assertEqual(code, 2)
        self.assertIn("--status", err)

    def test_ambiguous_or_missing_match(self):
        self.assertEqual(self.cmd(tracker, "track", "Zzz", "--status", "Screen")[0], 1)
        self.write("applications/tracker.md", self.path.read_text().replace(
            "| Globex | Controller", "| Acme Corp | Controller"))
        self.assertEqual(self.cmd(tracker, "track", "Acme", "--status", "Screen")[0], 1)
        code, out, _ = self.cmd(tracker, "track", "--show", "Acme", "--role", "Senior")
        self.assertEqual(code, 0)
        self.assertIn("Next check", out)

    def test_new_row(self):
        code, out, err = self.cmd(tracker, "track", "--new", "Hooli", "--role", "Senior Analyst",
                                  "--url", "https://example.com/h/1", "--source", "Board")
        self.assertEqual(code, 0, out + err)
        text = self.path.read_text()
        row = [l for l in text.split("\n") if l.startswith("| Hooli")][0]
        cells = tracker.split_row(row)
        self.assertEqual(cells[1], "[Senior Analyst](https://example.com/h/1)")
        self.assertTrue(cells[2].startswith("Applied\\|"))
        self.assertEqual(cells[7], d(7))
        self.assertTrue(text.rstrip().endswith("Notes below the table stay untouched."))
        self.assertEqual(self.cmd(tracker, "track", "--new", "Hooli", "--role", "Senior Analyst")[0], 1)

    def test_lint_after_write_flags_structure(self):
        self.write("applications/tracker.md", self.path.read_text().replace(
            "Applied\\| sent", "Bogus\\| sent"))
        code, out, _ = self.cmd(tracker, "track", "Acme", "--status", "Screen")
        self.assertEqual(code, 1)
        self.assertIn("[G2]", out)

    def test_invalid_edit_refused_file_untouched(self):
        before = self.path.read_text()
        code, out, err = self.cmd(tracker, "track", "Acme", "--set", "Next check=next week")
        self.assertEqual(code, 1)
        self.assertIn("[G3]", err)
        self.assertIn("refusing to write", err)
        self.assertEqual(self.path.read_text(), before)

    def test_pipeline_mode(self):
        code, out, err = self.cmd(tracker, "track", "--pipeline", "Hooli", "--status", "Pass")
        self.assertEqual(code, 0, out + err)
        text = (self.vault / "applications" / "pipeline.md").read_text()
        self.assertIn("| Remote | - | Pass | Review |", text)
        self.assertEqual(self.cmd(tracker, "track", "--pipeline", "Hooli", "--status", "Screen")[0], 2)

    def test_lint_command(self):
        code, out, _ = self.cmd(tracker, "lint")
        self.assertEqual(code, 0, out)
        self.assertIn("LINT PASS", out)


class ReconcileTest(VaultCase):
    def test_reconcile(self):
        self.records()
        (self.vault / "applications" / "acme-corp-senior-accountant").mkdir()
        (self.vault / "applications" / "globex-controller").mkdir()
        (self.vault / "applications" / "initech").mkdir()
        fails, warns = tracker.reconcile_report(self.vault)
        self.assertEqual(fails, [])
        self.assertTrue(any("Umbrella" in w for w in warns))
        self.assertTrue(any("example-co-finance-manager" in w for w in warns))
        # tracker terminal while pipeline still Apply -> FAIL
        p = self.vault / "applications" / "pipeline.md"
        p.write_text(p.read_text().replace("| Onsite | - | Closed |", "| Onsite | - | Apply |"))
        t = self.vault / "applications" / "tracker.md"
        t.write_text(t.read_text().replace("| Remote | - | Apply | - |", "| Remote | - | Sourced | - |"))
        fails, _ = tracker.reconcile_report(self.vault)
        self.assertTrue(any("Initech" in f and "Closed" in f for f in fails), fails)
        self.assertEqual(self.cmd(tracker, "reconcile")[0], 1)

    def test_reconcile_pipeline_still_sourced(self):
        self.records()
        p = self.vault / "applications" / "pipeline.md"
        p.write_text(p.read_text().replace("| Hybrid | - | Apply |", "| Hybrid | - | Reviewing |"))
        fails, _ = tracker.reconcile_report(self.vault)
        self.assertTrue(any("Globex" in f and "Reviewing" in f for f in fails), fails)


if __name__ == "__main__":
    unittest.main()
