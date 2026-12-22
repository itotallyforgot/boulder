import datetime
import unittest

from test_init import VaultCase

from boulder import weekly

TODAY = datetime.date.today()


class WeeklyTest(VaultCase):
    def test_missing_tables(self):
        code, _, err = self.cmd(weekly, "weekly")
        self.assertEqual(code, 1)
        self.assertIn("boulder init", err)

    def test_agenda(self):
        self.records()
        t = self.vault / "applications" / "tracker.md"
        t.write_text(t.read_text().replace(
            str(TODAY + datetime.timedelta(days=5)), str(TODAY - datetime.timedelta(days=4))))
        self.write("current-focus.md", "## This week (%s)\n" % (TODAY - datetime.timedelta(days=10)))
        app = self.vault / "applications" / "globex-controller"
        app.mkdir()
        (app / "prep-notes.md").write_text("x")
        (app / "round-1-prep.md").write_text("x")
        text = weekly.agenda(self.vault)
        self.assertIn("Pipeline: Sourced 2, Apply 4, Closed 1", text)
        self.assertIn("Tracker: Applied 2, Screen 1, Rejected 1", text)
        overdue = text.split("## Overdue next checks")[1].split("##")[0]
        self.assertIn("Acme Corp", overdue)
        due = text.split("## Due in the next 2 days")[1].split("##")[0]
        self.assertIn("Globex", due)
        self.assertIn("Vandelay / Accounting Lead: sourced 40 days ago", text)
        self.assertIn("WARN: current-focus.md is 10 days old", text)
        self.assertIn("globex-controller: 1 prep file(s), no debrief yet", text)
        self.assertIn("## Reflect", text)
        (app / "round-1-debrief.md").write_text("x")
        self.assertNotIn("globex-controller:", weekly.agenda(self.vault))

    def test_write_refuses_overwrite(self):
        self.records()
        code, out, _ = self.cmd(weekly, "weekly", "--write")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.vault / "weekly-reviews" / ("%s-agenda.md" % TODAY)).is_file())
        self.assertEqual(self.cmd(weekly, "weekly", "--write")[0], 1)


if __name__ == "__main__":
    unittest.main()
