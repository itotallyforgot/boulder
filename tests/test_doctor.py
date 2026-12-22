import datetime
import json
import unittest
from unittest import mock

from test_init import VaultCase

from boulder import doctor

TODAY = datetime.date.today()


class DoctorTest(VaultCase):
    def test_find_browser_type(self):
        b = doctor.find_browser()
        self.assertTrue(b is None or isinstance(b, str))
        with mock.patch("boulder.doctor.sys.platform", "linux"), \
                mock.patch("boulder.doctor.shutil.which", return_value=None), \
                mock.patch("boulder.doctor.os.name", "posix"):
            self.assertIsNone(doctor.find_browser())

    def test_healthy_vault_has_no_fail(self):
        self.records()
        self.write("current-focus.md", "## This week (%s)\n" % TODAY)
        self.write("interview/progress.md", "- [x] one\n- [x] two\n- [ ] three\n")
        self.write("sweeps/registry.md", "| Company | ATS | Slug | Tier | Notes |\n|---|---|---|---|---|\n"
                   "| Example Co | greenhouse | example | A | |\n")
        self.write("honesty/canonical-numbers.txt", "# comment\n30%\tclose cut\tcanon.md\n")
        results = dict((m, lvl) for lvl, m in doctor.checks(str(self.vault)))
        self.assertNotIn("FAIL", results.values(), results)
        self.assertEqual(results["intake: 2 of 3 steps done"], "WARN")
        self.assertEqual(results["registry: 1 board(s) in sweeps/registry.md"], "OK")
        self.assertEqual(results["honesty canon: 1 number(s) in canonical-numbers.txt"], "OK")
        self.assertEqual(results["search domains: 1 core"], "OK")
        code, out, _ = self.cmd(doctor, "doctor")
        self.assertEqual(code, 0, out)

    def test_tool_path_pack_source_and_whisper(self):
        cfg = json.loads((self.vault / "boulder.json").read_text())
        cfg["tool"] = str(self.tmp / "moved" / "boulder.py")
        (self.vault / "boulder.json").write_text(json.dumps(cfg))
        (self.vault / "pack.json").write_text(json.dumps({"name": "general"}))
        with mock.patch("boulder.doctor.shutil.which", lambda n: "/bin/whisper" if n == "whisper" else None):
            results = doctor.checks(str(self.vault))
        msgs = dict((m, l) for l, m in results)
        self.assertTrue(any(l == "WARN" and "moved" in m and '"tool"' in m for l, m in results), results)
        self.assertIn("pack general (from %s)" % (self.vault.resolve() / "pack.json"), msgs)
        self.assertTrue(any(l == "WARN" and m.startswith("whisper-cli not found") for l, m in results))

    def test_stale_focus(self):
        self.write("current-focus.md", "---\nlast_updated: %s\n---\n" % (TODAY - datetime.timedelta(days=9)))
        level, msg = doctor.focus_staleness(self.vault)
        self.assertEqual(level, "WARN")
        self.assertIn("9 days old", msg)

    def test_bad_config_and_missing_vault_fail(self):
        (self.vault / "boulder.json").write_text(json.dumps({"pack": "nope"}))
        self.assertIn(("FAIL", "pack 'nope' not found; available: general"),
                      doctor.checks(str(self.vault)))
        (self.vault / "boulder.json").write_text("{not json")
        self.assertTrue(any(l == "FAIL" and "parse" in m for l, m in doctor.checks(str(self.vault))))
        levels = [l for l, _ in doctor.checks(str(self.tmp / "nowhere"))]
        self.assertIn("FAIL", levels)


if __name__ == "__main__":
    unittest.main()
