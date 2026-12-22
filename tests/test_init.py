import argparse
import contextlib
import copy
import datetime
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from boulder import config  # noqa: E402
from boulder import init  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"


def dated(text, today=None):
    """Replace {D0}, {D+5}, {D-3} with ISO dates relative to today."""
    today = today or datetime.date.today()
    return re.sub(r"\{D([+-]?\d+)?\}",
                  lambda m: str(today + datetime.timedelta(days=int(m.group(1) or 0))), text)


def run_cmd(module, *argv):
    """Run one module's subcommand through a private parser -> (code, stdout, stderr)."""
    p = argparse.ArgumentParser()
    p.add_argument("--vault")
    module.add_parser(p.add_subparsers())
    args = p.parse_args([str(a) for a in argv])
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = args.func(args)
    return code, out.getvalue(), err.getvalue()


class VaultCase(unittest.TestCase):
    """Temp vault with boulder.json, a temp packs dir, and an applications/ folder."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        packs = self.tmp / "packs"
        packs.mkdir()
        (packs / "general.json").write_text(json.dumps(
            {"name": "general", "label": "General", "domains_core": ["accountant"]}))
        self._saved = (config.PACKS_DIR, config.TEMPLATE_DIR, config.REPO_ROOT)
        config.PACKS_DIR = packs
        self.vault = self.tmp / "vault"
        (self.vault / "applications").mkdir(parents=True)
        cfg = copy.deepcopy(config.DEFAULTS)
        cfg["name"] = "Jordan Example"
        cfg["contact"] = {"email": "jordan@example.com", "phone": "555-010-0199",
                          "location": "Springfield, IL", "links": ["https://example.com/jordan"]}
        config.save(self.vault, cfg)

    def tearDown(self):
        config.PACKS_DIR, config.TEMPLATE_DIR, config.REPO_ROOT = self._saved
        shutil.rmtree(self.tmp)

    def write(self, rel, text):
        p = self.vault / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def records(self):
        for name in ("tracker.md", "pipeline.md"):
            self.write("applications/" + name, dated((FIX / "records" / name).read_text()))

    def cmd(self, module, *argv):
        return run_cmd(module, "--vault", self.vault, *argv)


class InitTest(VaultCase):
    def setUp(self):
        super().setUp()
        tpl = self.tmp / "template"
        (tpl / "applications").mkdir(parents=True)
        (tpl / "START-HERE.md").write_text("start\n")
        (tpl / "applications" / "tracker.md").write_text("tracker\n")
        config.TEMPLATE_DIR = tpl
        repo = self.tmp / "repo"
        (repo / "interview").mkdir(parents=True)
        (repo / "interview" / "INTAKE.md").write_text("intake\n")
        config.REPO_ROOT = repo
        self.dest = self.tmp / "new-vault"

    @mock.patch.object(init, "_is_windows", lambda: False)  # POSIX output; Windows has its own test
    def test_creates_vault(self):
        code, out, _ = run_cmd(init, "init", self.dest, "--name", "Jordan Example")
        self.assertEqual(code, 0)
        self.assertEqual((self.dest / "START-HERE.md").read_text(), "start\n")
        self.assertEqual((self.dest / "interview" / "INTAKE.md").read_text(), "intake\n")
        cfg = json.loads((self.dest / "boulder.json").read_text())
        self.assertEqual(cfg["pack"], "general")
        self.assertEqual(cfg["name"], "Jordan Example")
        self.assertIn("*.wav", (self.dest / ".gitignore").read_text())
        self.assertIn("boulder interview", out)
        self.assertIn('BOULDER_VAULT="%s"' % self.dest.resolve(), out)
        self.assertEqual(cfg["tool"], str(config.REPO_ROOT / "boulder.py"))
        self.assertEqual(json.loads((self.dest / "pack.json").read_text())["name"], "general")
        self.assertIn("~/.zshrc", out)
        self.assertIn("Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md.", out)

    def test_windows_next_steps(self):
        with mock.patch.object(init, "_is_windows", lambda: True), \
                mock.patch.object(init.shutil, "which", lambda n: "C:/py.exe" if n == "py" else None):
            code, out, _ = run_cmd(init, "init", self.dest)
        self.assertEqual(code, 0)
        self.assertIn('$env:BOULDER_VAULT = "%s"' % self.dest.resolve(), out)
        self.assertIn('function boulder { py -3 "%s" @args }' % (config.REPO_ROOT / "boulder.py"), out)
        self.assertIn("$PROFILE", out)
        self.assertNotIn("export ", out)

    def test_vault_pack_used_only_when_name_matches(self):
        run_cmd(init, "init", self.dest)
        (self.dest / "pack.json").write_text(json.dumps({"name": "general", "domains_core": ["clerk"]}))
        self.assertEqual(config.load(self.dest)["search"]["domains_core"], ["clerk"])
        self.assertEqual(config.pack_source(self.dest, "general"), self.dest / "pack.json")
        (self.dest / "pack.json").write_text(json.dumps({"name": "tech", "domains_core": ["clerk"]}))
        self.assertEqual(config.load(self.dest)["search"]["domains_core"], ["accountant"])
        self.assertEqual(config.pack_source(self.dest, "general"), config.PACKS_DIR / "general.json")

    def test_bom_config_reads(self):
        (self.vault / "boulder.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"name": "Jordan Example"}).encode())
        self.assertEqual(config.load(self.vault)["name"], "Jordan Example")

    def test_refuses_non_empty_without_force(self):
        self.dest.mkdir()
        (self.dest / "mine.md").write_text("x")
        code, _, err = run_cmd(init, "init", self.dest)
        self.assertEqual(code, 1)
        self.assertIn("--force", err)

    def test_force_never_overwrites(self):
        self.dest.mkdir()
        (self.dest / "START-HERE.md").write_text("my edits\n")
        code, out, _ = run_cmd(init, "init", self.dest, "--force")
        self.assertEqual(code, 0)
        self.assertEqual((self.dest / "START-HERE.md").read_text(), "my edits\n")
        self.assertIn("START-HERE.md", out)
        self.assertTrue((self.dest / "applications" / "tracker.md").is_file())

    def test_unknown_pack(self):
        code, _, err = run_cmd(init, "init", self.dest, "--pack", "nope")
        self.assertEqual(code, 2)
        self.assertIn("general", err)

    def test_missing_template(self):
        config.TEMPLATE_DIR = self.tmp / "missing"
        code, _, err = run_cmd(init, "init", self.dest)
        self.assertEqual(code, 1)
        self.assertIn("template not found", err)


if __name__ == "__main__":
    unittest.main()
