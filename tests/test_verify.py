import argparse
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from boulder import ats, verify

FIX = Path(__file__).parent / "fixtures" / "ats"
GH = "https://job-boards.greenhouse.io/acme/jobs/4001001"
ASHBY_LIVE = "https://jobs.ashbyhq.com/globex/0f8fad5b-d9cb-469f-a165-70867728950e"
ASHBY_GONE = "https://jobs.ashbyhq.com/globex/99999999-9999-9999-9999-999999999999"
LEVER_GONE = "https://jobs.lever.co/initech/99999999-9999-9999-9999-999999999999"
WD = "https://initech.wd5.myworkdayjobs.com/en-US/Careers/job/Columbus-OH/Senior-Accountant_R10042"


def fixture(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def fake(url, payload=None):
    if "boards/acme/jobs/4001001" in url:
        return 200, fixture("greenhouse_job.json")
    if "boards/acme/jobs/" in url:
        return 404, None
    if "job-board/globex" in url:
        return 200, fixture("ashby.json")
    if "postings/initech" in url:
        return 200, fixture("lever.json")
    if "/wday/cxs/initech/Careers/job/Columbus-OH/Senior-Accountant_R10042" in url:
        return 200, {"jobPostingInfo": {"title": "Senior Accountant", "location": "Columbus, OH",
                                        "startDate": "2026-12-19", "jobDescription": "<p>Own the close.</p>"}}
    return 500, None


def jd(url, fetch=fake):
    with mock.patch.object(ats, "fetch_json", fetch):
        return verify.fetch_jd(url)


class FetchJDTest(unittest.TestCase):
    def test_keys(self):
        self.assertTrue(set(jd(GH)) >= {"live", "ats", "title", "location", "comp", "posted", "body", "url"})

    def test_greenhouse_live(self):
        r = jd(GH)
        self.assertIs(r["live"], True)
        self.assertEqual((r["ats"], r["title"], r["comp"]), ("greenhouse", "Senior Accountant", "$110K-$140K"))
        self.assertIn("month-end close", r["body"])
        self.assertEqual(r["posted"], "2026-12-01")

    def test_greenhouse_404_is_closed(self):
        self.assertIs(jd("https://boards.greenhouse.io/acme/jobs/4009999")["live"], False)

    def test_greenhouse_eu_404_needs_list_proof(self):
        url = "https://job-boards.eu.greenhouse.io/acme/jobs/4009999"

        def eu(listing):
            def f(u, payload=None):
                self.assertIn("boards-api.eu.greenhouse.io", u)
                if u.endswith("/jobs"):
                    return listing
                return 404, None
            return f
        self.assertIs(jd(url, eu((200, {"jobs": [{"id": 1}]})))["live"], False)
        self.assertIsNone(jd(url, eu((404, None)))["live"])
        self.assertIsNone(jd(url, eu((200, {"jobs": [{"id": 4009999}]})))["live"])

    def test_bad_url_is_unknown_not_crash(self):
        seen = []

        def record(u, payload=None):
            seen.append(u)
            raise ats.FetchError("offline")
        r = jd("https://jobs.lever.co/ini tech/abc", fetch=record)
        self.assertIsNone(r["live"])
        self.assertIn("/ini%20tech?", seen[0])
        r = jd("https://init?ech.wd5.myworkdayjobs.com/Careers/job/X/Y_R1")
        self.assertIsNone(r["live"])

    def test_ashby_feed_membership(self):
        r = jd(ASHBY_LIVE)
        self.assertIs(r["live"], True)
        self.assertEqual(r["comp"], "$180K-$220K")
        self.assertIs(jd(ASHBY_GONE)["live"], False)
        # unlisted jobs are still open via direct link
        self.assertIs(jd("https://jobs.ashbyhq.com/globex/16fd2706-8baf-433b-82eb-8c7fada847da")["live"], True)

    def test_lever(self):
        self.assertIs(jd("https://jobs.lever.co/initech/a3bb189e-8bf9-3888-9912-ace4e6543002")["live"], True)
        self.assertIs(jd(LEVER_GONE)["live"], False)

    def test_workday(self):
        r = jd(WD)
        self.assertIs(r["live"], True)
        self.assertEqual(r["body"], "Own the close.")

    def test_unknown_is_none_never_false(self):
        self.assertIsNone(jd("https://www.example.com/careers/123")["live"])
        self.assertIsNone(jd("https://jobs.lever.co/initech/x", fetch=lambda u, p=None: (404, None))["live"])

        def down(url, payload=None):
            raise ats.FetchError("timed out")
        r = jd(GH, fetch=down)
        self.assertIsNone(r["live"])
        self.assertIn("timed out", r["note"])
        self.assertIsNone(jd("https://jobs.smartrecruiters.com/ExampleCo/744000012345678")["live"])


class VerifyCommandTest(unittest.TestCase):
    def run_cmd(self, *urls):
        p = argparse.ArgumentParser()
        verify.add_parser(p.add_subparsers())
        args = p.parse_args(["verify"] + list(urls))
        out = io.StringIO()
        with mock.patch.object(ats, "fetch_json", fake), redirect_stdout(out):
            code = args.func(args)
        return code, out.getvalue()

    def test_exit_codes(self):
        self.assertEqual(self.run_cmd(GH, ASHBY_LIVE)[0], 0)
        code, out = self.run_cmd(GH, ASHBY_GONE)
        self.assertEqual(code, 1)
        self.assertIn("CLOSED", out)
        code, out = self.run_cmd(GH, "https://www.example.com/x")
        self.assertEqual(code, 3)
        self.assertIn("UNKNOWN", out)


if __name__ == "__main__":
    unittest.main()
