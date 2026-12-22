import argparse
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from boulder import ats, probe, sweep


class DetectTest(unittest.TestCase):
    def test_patterns(self):
        cases = {
            "https://boards.greenhouse.io/acme": ("greenhouse", "acme"),
            "https://boards.greenhouse.io/acme/jobs/4001001": ("greenhouse", "acme"),
            "https://job-boards.greenhouse.io/acme/jobs/4001001?gh_src=x": ("greenhouse", "acme"),
            "https://boards.greenhouse.io/embed/job_board?for=acme": ("greenhouse", "acme"),
            "https://jobs.lever.co/initech": ("lever", "initech"),
            "https://jobs.lever.co/initech/a3bb189e-8bf9-3888-9912-ace4e6543002/apply": ("lever", "initech"),
            "https://jobs.ashbyhq.com/globex": ("ashby", "globex"),
            "jobs.ashbyhq.com/globex/0f8fad5b-d9cb-469f-a165-70867728950e": ("ashby", "globex"),
            "https://examplecorp.wd5.myworkdayjobs.com/en-US/External_Careers": ("workday", "examplecorp/wd5/External_Careers"),
            "https://examplecorp.wd1.myworkdayjobs.com/Careers/job/Remote/Senior_R1": ("workday", "examplecorp/wd1/Careers"),
            "https://jobs.smartrecruiters.com/ExampleCo/744000012345678": ("smartrecruiters", "ExampleCo"),
            "https://careers.smartrecruiters.com/ExampleCo": ("smartrecruiters", "ExampleCo"),
            "https://www.example.com/careers": (None, None),
        }
        for url, want in cases.items():
            self.assertEqual(probe.detect_from_url(url), want, url)

    def test_slug_candidates(self):
        self.assertEqual(probe.slug_candidates("The Acme Corp, Inc."), ["acme"])
        self.assertEqual(probe.slug_candidates("Globex Corporation"), ["globex"])
        self.assertEqual(probe.slug_candidates("Initech Software Labs"),
                         ["initechsoftwarelabs", "initech-software-labs", "initech"])
        self.assertEqual(probe.slug_candidates("Example Co."), ["example"])
        self.assertEqual(probe.slug_candidates("Inc."), [])


def fake_fetch(url, payload=None):
    if "boards/acme/jobs" in url:
        return 200, {"jobs": [{"id": 1, "title": "Senior Accountant", "location": {"name": "Remote"}}]}
    if "job-board/acme" in url:
        return 200, {"jobs": []}
    if "smartrecruiters" in url:
        return 200, {"content": [], "totalFound": 0}
    return 404, None


class ProbeCommandTest(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.vault)
        (self.vault / "boulder.json").write_text(json.dumps({"name": "Jordan Example"}), encoding="utf-8")

    def run_probe(self, *argv, fetch=fake_fetch):
        p = argparse.ArgumentParser()
        p.add_argument("--vault")
        probe.add_parser(p.add_subparsers())
        args = p.parse_args(["--vault", str(self.vault), "probe"] + list(argv))
        out = io.StringIO()
        with mock.patch.object(ats, "fetch_json", fetch), mock.patch.object(ats.time, "sleep"), \
                redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = args.func(args)
        return code, out.getvalue()

    def test_name_probe(self):
        code, out = self.run_probe("Acme Inc")
        self.assertEqual(code, 0)
        self.assertIn("confirmed    greenhouse      acme (1 jobs)", out)
        self.assertIn("unconfirmed  ashby           acme (board exists, no jobs)", out)
        self.assertNotIn("smartrecruiters", out)          # SR answers 200/empty for any slug
        self.assertIn("| Acme Inc | greenhouse | acme | B |", out)

    def test_not_found_suggests_workday_url(self):
        code, out = self.run_probe("Nobody Here")
        self.assertEqual(code, 3)
        self.assertIn("Workday boards can't be guessed", out)

    def test_url_probe(self):
        code, out = self.run_probe("https://boards.greenhouse.io/acme")
        self.assertEqual(code, 0)
        self.assertIn("| acme | greenhouse | acme |", out)

    def test_eu_url_probe_and_append_hint(self):
        self.assertEqual(probe.detect_from_url("https://job-boards.eu.greenhouse.io/acme/jobs/1"),
                         ("greenhouse", "eu:acme"))
        self.assertEqual(probe.detect_from_url("https://boards.eu.greenhouse.io/acme"), ("greenhouse", "eu:acme"))
        seen = []

        def fetch(url, payload=None):
            seen.append(url)
            return fake_fetch(url, payload)
        code, out = self.run_probe("https://boards.eu.greenhouse.io/acme", fetch=fetch)
        self.assertEqual(code, 0)
        self.assertTrue(seen[0].startswith("https://boards-api.eu.greenhouse.io/"), seen)
        self.assertIn("| acme | greenhouse | eu:acme |", out)
        self.assertIn("add with --append", out)
        self.assertNotIn("add with --append", self.run_probe("Acme Inc", "--append")[1])

    def test_network_error_is_not_not_found(self):
        def down(url, payload=None):
            raise ats.FetchError("URLError after 3 tries: down")
        code, out = self.run_probe("https://jobs.lever.co/initech", fetch=down)
        self.assertEqual(code, 3)
        self.assertIn("couldn't check", out)

    def test_append_creates_header_and_skips_duplicates(self):
        self.run_probe("Acme Inc", "--append")
        self.run_probe("Acme Inc", "--append")
        path = self.vault / "sweeps" / "registry.md"
        rows = sweep.read_table(path, probe.REGISTRY_HEADER)
        self.assertEqual([(r["ATS"], r["Slug"]) for r in rows], [("greenhouse", "acme")])
        self.assertIn("| Company | ATS | Slug | Tier | Notes |", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
