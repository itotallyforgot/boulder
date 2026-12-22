import argparse
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from boulder import config, interview

TEMPLATE = Path(__file__).resolve().parent.parent / "vault-template"

PACK = {"name": "tech", "seniority_ladder": [
    {"level": "mid", "terms": ["engineer"], "scope": 0.4},
    {"level": "senior", "terms": ["senior"], "scope": 0.6},
    {"level": "staff", "terms": ["staff"], "scope": 0.8}]}

FULL = [
    # basics
    "Jordan Example", "Senior Engineer", "jordan@example.com", "", "Remote",
    "https://example.com/jordan", "tech",
    # goals
    "Senior Engineer, Staff Engineer", "senior", "Q2",
    # constraints
    "remote-first", "", "US, CA", "No sponsorship needed", "travel over 25%", "Initech",
    # comp
    "150,000", "", "unvalued equity counts as 0",
    # targets
    "Acme Corp, Globex", "Acme Corp",
    # history
    "y", "Globex", "Platform Engineer", "Mar 2021", "Present", "Owns the build system", "6",
    "Cut CI time by caching builds", "40% faster", "CI dashboard", "",
    "n",
]


class Script:
    """Feeds answers in order; raises KeyboardInterrupt after `stop_after` answers."""

    def __init__(self, answers, stop_after=None):
        self.answers, self.stop_after, self.prompts = list(answers), stop_after, []

    def __call__(self, prompt):
        if self.stop_after is not None and len(self.prompts) >= self.stop_after:
            raise KeyboardInterrupt
        self.prompts.append(prompt)
        if not self.answers:
            raise AssertionError("script ran out at prompt: %r" % prompt)
        return self.answers.pop(0)


def quiet(*a, **k):
    pass


class InterviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        packs = self.tmp / "packs"
        packs.mkdir()
        (packs / "tech.json").write_text(json.dumps(PACK))
        (packs / "general.json").write_text(json.dumps({"name": "general"}))
        self._packs_dir = config.PACKS_DIR
        config.PACKS_DIR = packs
        self.vault = self.tmp / "vault"
        shutil.copytree(str(TEMPLATE), str(self.vault))
        config.save(self.vault, dict(config.DEFAULTS, pack="general"))

    def tearDown(self):
        config.PACKS_DIR = self._packs_dir
        shutil.rmtree(str(self.tmp))

    def run_all(self, script, **kw):
        return interview.run_interview(self.vault, script, out=quiet, **kw)

    def test_full_run_writes_answers(self):
        script = Script(FULL)
        answers = self.run_all(script)
        self.assertEqual(script.answers, [])
        saved = json.loads(interview.answers_path(self.vault).read_text())
        self.assertEqual(saved, answers)
        self.assertEqual(saved["basics"]["pack"], "tech")
        self.assertEqual(saved["goals"]["target_titles"], ["Senior Engineer", "Staff Engineer"])
        self.assertEqual(saved["comp"]["comp_floor_base"], 150000)
        self.assertEqual(saved["comp"]["comp_currency"], "USD")  # Enter kept the config default
        role = saved["history"]["roles"][0]
        self.assertEqual(role["team_size"], 6)
        self.assertEqual(role["accomplishments"][0]["metric"], "40% faster")
        self.assertTrue(interview.is_complete(saved))

    def test_apply_is_idempotent(self):
        answers = self.run_all(Script(FULL))
        interview.apply(self.vault, answers, out=quiet)
        interview.apply(self.vault, answers, out=quiet)
        cfg = json.loads((self.vault / "boulder.json").read_text())
        self.assertEqual(cfg["name"], "Jordan Example")
        self.assertEqual(cfg["pack"], "tech")
        self.assertEqual(cfg["contact"]["email"], "jordan@example.com")
        self.assertEqual(cfg["search"]["seniority_min"], "senior")
        self.assertEqual(cfg["search"]["remote"], "remote-first")
        self.assertEqual(cfg["search"]["countries_ok"], ["US", "CA"])
        self.assertEqual(cfg["search"]["comp_floor_base"], 150000)
        self.assertEqual(cfg["search"]["exclude_companies"], ["Initech"])
        self.assertEqual(cfg["search"]["tier_a_companies"], ["Acme Corp"])
        self.assertNotIn("target_titles", json.dumps(cfg))  # titles live in strategy.md
        strategy = (self.vault / "strategy.md").read_text()
        self.assertEqual(strategy.count(interview.START), 1)
        self.assertIn("Senior Engineer, Staff Engineer", strategy)
        self.assertIn("## Operating principles", strategy)  # text outside the markers kept
        targets = (self.vault / "targets.md").read_text()
        self.assertIn("**Tier A companies:** Acme Corp", targets)
        bank = (self.vault / "resume" / "bullet-bank.md").read_text()
        self.assertEqual(bank.count("## Globex: Platform Engineer (Mar 2021 - Present)"), 1)
        self.assertEqual(bank.count("`acc:todo-globex-1` `unverified`"), 1)
        self.assertIn("<!-- source: CI dashboard -->", bank)
        progress = (self.vault / "interview" / "progress.md").read_text()
        for line in progress.splitlines():
            if line.endswith("(cli)"):
                self.assertTrue(line.startswith("- [x]"), line)

    def test_resume_skips_answered(self):
        with self.assertRaises(KeyboardInterrupt):
            self.run_all(Script(FULL, stop_after=3))
        self.assertEqual(json.loads(interview.answers_path(self.vault).read_text())["basics"],
                         {"name": "Jordan Example", "headline": "Senior Engineer",
                          "email": "jordan@example.com"})
        script = Script(FULL[3:])
        answers = self.run_all(script)
        self.assertTrue(script.prompts[0].startswith("Phone"))
        self.assertTrue(interview.is_complete(answers))

    def test_resume_mid_role(self):
        n = FULL.index("Globex") + 2  # stop after employer and title
        with self.assertRaises(KeyboardInterrupt):
            self.run_all(Script(FULL, stop_after=n))
        script = Script(FULL[n:])
        answers = self.run_all(script)
        self.assertTrue(script.prompts[0].strip().startswith("Start"))
        self.assertEqual(len(answers["history"]["roles"]), 1)

    def test_reset_clears(self):
        self.run_all(Script(FULL))
        script = Script(FULL)
        self.run_all(script, reset=True)
        self.assertEqual(script.answers, [])  # every question asked again

    def test_section_reasks_only_that_section(self):
        self.run_all(Script(FULL))
        script = Script(["remote-only", "", "", "", "", ""])
        answers = self.run_all(script, section="constraints")
        self.assertEqual(len(script.prompts), 6)
        self.assertEqual(answers["constraints"]["remote"], "remote-only")
        self.assertEqual(answers["constraints"]["exclude_companies"], ["Initech"])  # Enter kept it

    def test_help_and_validation(self):
        out = []
        f = {"key": "n", "prompt": "Number", "kind": "int", "help": "a number"}
        got = interview.ask_field(f, Script(["?", "lots", "1,200"]), {}, out=out.append)
        self.assertEqual(got, 1200)
        self.assertEqual(out[0], "a number")
        c = {"key": "c", "prompt": "Mode", "kind": "choice", "choices": ["a", "b"]}
        self.assertEqual(interview.ask_field(c, Script(["z", "2"]), {}, out=quiet), "b")

    def test_replace_block_adds_markers(self):
        p = self.vault / "plain.md"
        p.write_text("# Plain\n")
        interview.replace_block(p, "one")
        interview.replace_block(p, "two")
        text = p.read_text()
        self.assertEqual(text.count(interview.START), 1)
        self.assertIn("two", text)
        self.assertNotIn("one", text)

    def test_command_ctrl_c_and_apply(self):
        args = argparse.Namespace(vault=str(self.vault), section=None, reset=False, apply=True)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(interview.run(args, ask=Script([], stop_after=0)), 1)  # nothing saved
            args.apply = False
            self.assertEqual(interview.run(args, ask=Script(FULL, stop_after=2)), 0)
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(interview.run(args, ask=Script(FULL[2:])), 0)
        cfg = json.loads((self.vault / "boulder.json").read_text())
        self.assertEqual(cfg["name"], "Jordan Example")  # asked in an earlier sitting: first completion applies all
        self.assertEqual(cfg["contact"]["email"], "jordan@example.com")
        cfg["name"] = "J. Example"
        (self.vault / "boulder.json").write_text(json.dumps(cfg))
        args.apply = True
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(interview.run(args, ask=Script([])), 0)
        self.assertIn('name: "J. Example" -> "Jordan Example"', out.getvalue())  # explicit --apply rewrites all

    def test_rerun_does_not_undo_hand_edits(self):
        args = argparse.Namespace(vault=str(self.vault), section=None, reset=False, apply=False)
        with redirect_stdout(io.StringIO()):
            interview.run(args, ask=Script(FULL))
        cfg = config.raw(self.vault)
        cfg["search"]["remote"] = "any"
        cfg["search"]["locations_ok"] = ["Columbus"]  # the interview answered []
        config.save(self.vault, cfg)
        before = (self.vault / "boulder.json").read_text()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(interview.run(args, ask=Script([])), 0)
        self.assertEqual((self.vault / "boulder.json").read_text(), before)
        self.assertIn("Nothing applied", out.getvalue())

    def test_apply_pack_change_copies_pack(self):
        (self.vault / "pack.json").write_text(json.dumps({"name": "general", "edited": True}))
        answers = self.run_all(Script(FULL))
        out = []
        interview.apply(self.vault, answers, out=out.append)
        self.assertEqual(json.loads((self.vault / "pack.json").read_text())["name"], "tech")
        self.assertTrue(json.loads((self.vault / "pack.json.bak").read_text())["edited"])
        self.assertTrue(any(l.startswith("pack.json:") for l in out), out)
        self.assertEqual(config.load(self.vault)["_pack"]["name"], "tech")


if __name__ == "__main__":
    unittest.main()
