import sys
import types
import unittest
from unittest import mock

from test_init import VaultCase

from boulder import apps, config


def fake_verify(result=None, exc=None):
    mod = types.ModuleType("boulder.verify")

    def fetch_jd(url):
        if exc:
            raise exc
        return result
    mod.fetch_jd = fetch_jd
    return mod


class NewAppTest(VaultCase):
    def folder(self, slug="acme-corp-senior-accountant"):
        return self.vault / "applications" / slug

    def test_bad_slug(self):
        self.assertEqual(self.cmd(apps, "new-app", "Acme Corp")[0], 2)
        self.assertEqual(self.cmd(apps, "new-app", "acme--corp")[0], 2)

    def test_scaffold_without_url(self):
        cfg = config.raw(self.vault)
        cfg["search"]["exclude_companies"] = ["Acme Corp"]
        cfg["search"]["comp_floor_base"] = 90000
        config.save(self.vault, cfg)
        code, out, _ = self.cmd(apps, "new-app", "acme-corp-senior-accountant",
                                "--company", "Acme Corp", "--role", "Senior Accountant")
        self.assertEqual(code, 0)
        names = sorted(p.name for p in self.folder().iterdir())
        self.assertEqual(names, ["correspondence-log.md", "fit-vet.md", "jd.md", "prep-notes.md"])
        vet = (self.folder() / "fit-vet.md").read_text()
        self.assertIn("90,000 USD base", vet)
        self.assertIn("| Excluded company | 1 on your exclude list | Acme Corp | FAIL |", vet)
        self.assertIn("**/25**", vet)
        self.assertIn("TODO", (self.folder() / "jd.md").read_text())
        self.assertIn('boulder track --new "Acme Corp" --role "Senior Accountant"', out)

    def test_never_overwrites(self):
        self.folder().mkdir()
        (self.folder() / "jd.md").write_text("mine\n")
        self.cmd(apps, "new-app", "acme-corp-senior-accountant")
        self.assertEqual((self.folder() / "jd.md").read_text(), "mine\n")

    def test_live_jd_is_captured(self):
        jd = {"live": True, "ats": "greenhouse", "title": "Senior Accountant", "location": "Remote",
              "comp": "$90,000 - $110,000", "posted": "2026-12-01", "body": "Do the close.",
              "url": "https://example.com/j/1"}
        with mock.patch.dict(sys.modules, {"boulder.verify": fake_verify(jd)}):
            code, _, _ = self.cmd(apps, "new-app", "acme-corp-senior-accountant", "--url", jd["url"])
        self.assertEqual(code, 0)
        text = (self.folder() / "jd.md").read_text()
        self.assertIn('title: "Senior Accountant"', text)
        self.assertIn("Do the close.", text)
        self.assertIn("$90,000 - $110,000", (self.folder() / "fit-vet.md").read_text())

    def test_unknown_or_failed_fetch_writes_template(self):
        url = "https://example.com/j/2"
        cases = [fake_verify({"live": None, "body": ""}),
                 fake_verify(exc=OSError("network down")),
                 None]  # None in sys.modules -> ImportError
        for i, mod in enumerate(cases):
            slug = "case-%d" % i
            with mock.patch.dict(sys.modules, {"boulder.verify": mod}):
                code, out, _ = self.cmd(apps, "new-app", slug, "--url", url)
            self.assertEqual(code, 0)
            self.assertIn("WARN", out)
            text = (self.folder(slug) / "jd.md").read_text()
            self.assertIn("TODO", text)
            self.assertIn(url, text)


if __name__ == "__main__":
    unittest.main()
