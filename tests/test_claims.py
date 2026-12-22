import shutil
import unittest
from unittest import mock

from test_init import FIX, VaultCase

from boulder import claims, config


class ClaimsTest(VaultCase):
    def setUp(self):
        super().setUp()
        shutil.copytree(FIX / "claims" / "honesty", self.vault / "honesty")
        shutil.copytree(FIX / "claims" / "resume", self.vault / "resume")
        self.variants = self.vault / "resume" / "variants"
        self.variants.mkdir()
        for name in ("variant-clean.md", "variant-bad.md"):
            shutil.copy(FIX / "claims" / name, self.variants / name)

    def test_clean_variant_passes(self):
        fails, warns = claims.lint_variant(self.vault, self.variants / "variant-clean.md")
        self.assertEqual(fails, [])
        code, out, _ = self.cmd(claims, "claims", "variant-clean")
        self.assertEqual(code, 0, out)
        self.assertIn("CLAIMS PASS", out)

    def test_five_planted_violations(self):
        fails, _ = claims.lint_variant(self.vault, self.variants / "variant-bad.md")
        joined = "\n".join(fails)
        self.assertTrue(any(f.startswith("BANNED") and "single-handedly" in f for f in fails), joined)
        self.assertTrue(any(f.startswith("NUMBERS") and "'65%'" in f for f in fails), joined)
        self.assertTrue(any(f.startswith("DASHES") for f in fails), joined)
        self.assertTrue(any(f.startswith("NUMBERS") and "'$3M'" in f for f in fails), joined)
        self.assertTrue(any(f.startswith("UNVERIFIED") for f in fails), joined)
        self.assertEqual(len(fails), 5, joined)
        self.assertEqual(self.cmd(claims, "claims", str(self.variants / "variant-bad.md"))[0], 1)

    def test_number_exemptions(self):
        line = ("Call 555-123-4567 or see https://example.com/a/2024/99 or a@b99.com; "
                "5G, A100, v1.2, Q4, 2019-2023, 2018.")
        self.assertEqual([t for t in claims.numbers(line) if not claims.exempt(t, set())], [])
        # small counts need a canonical row unless honesty.exempt_small_ints covers them
        self.assertFalse(claims.exempt("4", set()))
        self.assertTrue(claims.exempt("12", set(), small=12))
        self.assertFalse(claims.exempt("13", set(), small=12))
        self.assertEqual(claims.numbers("grew 1,200 users ~40% to $2.5M, 3x, 20-30%."),
                         ["1200", "40%", "$2.5M", "3x", "20-30%"])

    def test_lint_allow_scoped_and_watch(self):
        v = self.variants / "v.md"
        v.write_text("---\nstatus: draft\n---\n## Summary\n"
                     "I single-handedly did it. lint-allow\n"
                     "Led a team that worked to cut month-end close significantly.\n")
        fails, warns = claims.lint_variant(self.vault, v)
        self.assertFalse(any(f.startswith("BANNED") for f in fails))
        self.assertTrue(any(f.startswith("SCOPED") for f in fails), fails)
        self.assertTrue(any(w.startswith("WATCH") and "own the outcome" in w for w in warns), warns)

    def test_pdf_without_pdftotext_warns(self):
        with mock.patch("boulder.claims.shutil.which", return_value=None):
            fails, warns = claims.lint_variant(self.vault, self.variants / "variant-clean.md", pdf="x.pdf")
        self.assertEqual(fails, [])
        self.assertTrue(any("pdftotext" in w for w in warns))

    def test_novel(self):
        out = claims.novel(self.vault, self.variants / "variant-clean.md")
        self.assertTrue(any("Owns consolidation" in o for o in out), out)
        self.assertFalse(any("Saved $1.2M" in o for o in out), out)

    def test_small_int_exemption_configurable(self):
        v = self.variants / "v.md"
        v.write_text("---\nstatus: draft\n---\n## Summary\nRan close for 4 entities in 10 days.\n")
        fails, _ = claims.lint_variant(self.vault, v)
        self.assertEqual(sorted(f.split("'")[1] for f in fails if f.startswith("NUMBERS")), ["10", "4"])
        cfg = config.raw(self.vault)
        cfg["honesty"]["exempt_small_ints"] = 10
        config.save(self.vault, cfg)
        self.assertEqual(claims.lint_variant(self.vault, v)[0], [])

    def test_space_separated_rows_and_format(self):
        h = self.vault / "honesty"
        (h / "banned-claims.txt").write_text("single-handedly    nobody did it alone\nlonely-regex\n")
        (h / "canonical-numbers.txt").write_text(
            "30%  close time cut  canon.md\n$1.2M\tsavings\tmemo\n40\tentities\tcanon\n"
            "2,500\tinvoices\tcanon\n8\tyears\tcanon\n5\tentities\tcanon\n401(k)\tplan\texempt\n"
            "99\tno source\n")
        v = self.variants / "v.md"
        v.write_text("---\nstatus: draft\n---\n## Summary\nI single-handedly cut close by 30%.\n")
        fails, _ = claims.lint_variant(self.vault, v)
        self.assertTrue(any(f.startswith("BANNED") and "nobody did it alone" in f for f in fails), fails)
        self.assertFalse(any(f.startswith("NUMBERS") for f in fails), fails)
        fmt = [f for f in fails if f.startswith("FORMAT")]
        self.assertEqual(len(fmt), 2, fails)  # lonely-regex (1 of 2), 99 (2 of 3)

    def test_bom_files_read_clean(self):
        for name in ("banned-claims.txt", "canonical-numbers.txt"):
            p = self.vault / "honesty" / name
            p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())
        v = self.variants / "variant-clean.md"
        v.write_bytes(b"\xef\xbb\xbf" + v.read_bytes())
        fails, _ = claims.lint_variant(self.vault, v)
        self.assertEqual(fails, [])

    def test_bad_regex_is_a_failure(self):
        (self.vault / "honesty" / "banned-claims.txt").write_text("([unclosed\treason\n")
        fails, _ = claims.lint_variant(self.vault, self.variants / "variant-clean.md")
        self.assertTrue(any(f.startswith("REGEX") for f in fails))


if __name__ == "__main__":
    unittest.main()
