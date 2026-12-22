import shutil
import unittest
from unittest import mock

from test_init import FIX, VaultCase

from boulder import render

GOOD = (FIX / "claims" / "variant-clean.md").read_text()


class ParseTest(unittest.TestCase):
    def test_parse_good(self):
        data = render.parse_variant(GOOD)
        self.assertEqual(data["fm"]["status"], "draft")
        self.assertEqual([c["company"] for c in data["experience"]], ["Globex", "Acme Corp"])
        role = data["experience"][0]["roles"][0]
        self.assertEqual(role["title"], "Senior Accountant")
        self.assertEqual(role["dates"], "Mar 2021 - Present")
        self.assertEqual(role["scope"], "Owns consolidation for 40 entities.")
        self.assertEqual(len(role["bullets"]), 2)
        self.assertEqual(data["projects"], [("Close checklist", "open template for month-end close, 2019-2020")])
        self.assertEqual(data["skills"], [("Tools", "Excel, SQL, NetSuite")])

    def test_contract_violations_are_line_numbered(self):
        bad = ("---\nstatus: draft\n---\n## Experience\n### Globex\n"
               "**Senior Accountant** - Springfield - 2021\n"      # line 6: bad header
               "**Accountant** | Remote | Jan - Present\n"          # line 7: no year
               "## Projects\n- Thing without separator\n")         # line 9
        with self.assertRaises(ValueError) as cm:
            render.parse_variant(bad)
        msg = str(cm.exception)
        self.assertIn("line 6: role header must be", msg)
        self.assertIn("line 7: dates 'Jan - Present' need a year", msg)
        self.assertIn("line 9: project lines look like", msg)
        self.assertIn("missing ## Summary", msg)

    def test_html_comments_ignored(self):
        text = GOOD.replace("## Summary", "<!-- guidance\nspanning lines -->\n## Summary")
        self.assertEqual(render.parse_variant(text)["summary"], render.parse_variant(GOOD)["summary"])

    def test_build_html(self):
        cfg = {"name": "Jordan <Example>", "headline": "Senior Accountant",
               "contact": {"email": "jordan@example.com", "phone": "", "location": "Springfield, IL",
                           "links": ["example.com/jordan"]},
               "resume": {"accent": "red;}</style>"}}
        out = render.build_html(cfg, render.parse_variant(GOOD))
        self.assertIn("<h1>Jordan &lt;Example&gt;</h1>", out)
        self.assertIn("#1f4e79", out)                       # bad accent falls back
        self.assertIn('<a href="https://example.com/jordan">example.com/jordan</a>', out)
        self.assertIn("size: Letter; margin: 0.5in", out)
        order = [out.index("<h2>%s</h2>" % s) for s in render.SECTIONS]
        self.assertEqual(order, sorted(order))
        self.assertNotIn("<table", out)
        self.assertNotIn("<img", out)


class RenderCmdTest(VaultCase):
    def setUp(self):
        super().setUp()
        shutil.copytree(FIX / "claims" / "honesty", self.vault / "honesty")
        self.variant = self.write("resume/variants/acme-senior.md", GOOD)

    def test_no_browser_writes_html_only(self):
        with mock.patch("boulder.doctor.find_browser", return_value=None):
            code, out, err = self.cmd(render, "render", "acme-senior")
        self.assertEqual(code, 0, out + err)
        html = self.vault / "resume/exports/acme-senior/Jordan-Example-Resume-acme-senior.html"
        self.assertTrue(html.is_file())
        self.assertIn("Print > Save as PDF", out)
        self.assertIn("status: draft", self.variant.read_text())

    def test_claims_failure_blocks(self):
        shutil.copy(FIX / "claims" / "variant-bad.md", self.vault / "resume/variants/bad.md")
        code, out, _ = self.cmd(render, "render", "bad", "--html-only")
        self.assertEqual(code, 1)
        self.assertIn("render blocked", out)
        self.assertFalse((self.vault / "resume/exports/bad").exists())

    def test_contract_failure(self):
        self.write("resume/variants/broken.md", "## Summary\nHi.\n")
        code, out, _ = self.cmd(render, "render", "broken", "--skip-claims")
        self.assertEqual(code, 1)
        self.assertIn("missing ## Experience", out)

    def test_pdf_path_updates_status(self):
        def fake_print(browser, html_path, pdf_path):
            pdf_path.write_bytes(b"%PDF-1.4 fake")
        with mock.patch("boulder.doctor.find_browser", return_value="/fake/chrome"), \
                mock.patch("boulder.render.print_pdf", side_effect=fake_print), \
                mock.patch("boulder.render.ats_checks", return_value=([], [])):
            code, out, err = self.cmd(render, "render", "acme-senior")
        self.assertEqual(code, 0, out + err)
        self.assertIn("status: rendered            # draft|rendered", self.variant.read_text())
        self.assertIn("JD:  https://example.com/jobs/123", out)
        self.assertIn("Jordan-Example-Resume-acme-senior.pdf", out)

    def test_browser_failure_falls_back(self):
        with mock.patch("boulder.doctor.find_browser", return_value="/fake/chrome"), \
                mock.patch("boulder.render.print_pdf", return_value="boom"):
            code, out, _ = self.cmd(render, "render", "acme-senior")
        self.assertEqual(code, 1)
        self.assertIn("Print > Save as PDF", out)


if __name__ == "__main__":
    unittest.main()
