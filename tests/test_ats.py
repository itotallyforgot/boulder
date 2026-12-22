import json
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest import mock

from boulder import ats

FIX = Path(__file__).parent / "fixtures" / "ats"


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


class ParserTest(unittest.TestCase):
    def test_greenhouse_list(self):
        ps = ats.parse_greenhouse(load("greenhouse_jobs.json"), "acme", "Acme Corp")
        p = ps[0]
        self.assertEqual(p["ats"], "greenhouse")
        self.assertEqual(p["id"], "4001001")
        self.assertEqual(p["url"], "https://job-boards.greenhouse.io/acme/jobs/4001001")
        self.assertEqual(p["posted"], "2026-12-01")      # first_published, not updated_at
        self.assertTrue(p["remote"])
        self.assertFalse(ps[1]["remote"])
        self.assertEqual(p["body"], "")
        self.assertEqual(p["comp_source"], "")

    def test_greenhouse_single_structured_comp_wins(self):
        p = ats.gh_job(load("greenhouse_job.json"), "acme", "Acme Corp")
        self.assertEqual((p["comp_min"], p["comp_max"], p["comp_currency"]), (110000, 140000, "USD"))
        self.assertEqual(p["comp_source"], "structured")
        self.assertIn("month-end close", p["body"])
        self.assertNotIn("<p>", p["body"])

    def test_greenhouse_prose_comp_when_no_ranges(self):
        d = load("greenhouse_job.json")
        del d["pay_input_ranges"]
        p = ats.gh_job(d, "acme", "Acme Corp")
        self.assertEqual((p["comp_min"], p["comp_max"], p["comp_source"]), (95000, 125000, "prose"))

    def test_ashby(self):
        ps = ats.parse_ashby(load("ashby.json"), "globex", "Globex")
        self.assertEqual(len(ps), 2)                       # unlisted job dropped
        c = ps[0]
        self.assertTrue(c["remote"])                       # workplaceType, not isRemote
        self.assertEqual((c["comp_min"], c["comp_max"], c["comp_source"]), (180000, 220000, "structured"))
        self.assertEqual(c["posted"], "2026-12-05")
        self.assertIn("must reside", c["body"])
        h = ps[1]
        self.assertFalse(h["remote"])
        self.assertIn("Columbus, OH", h["location"])
        self.assertIn("(Hybrid)", h["location"])
        self.assertEqual(len(ats.parse_ashby(load("ashby.json"), "globex", "Globex", listed_only=False)), 3)

    def test_lever_hourly_annualized(self):
        ps = ats.parse_lever(load("lever.json"), "initech", "Initech")
        p = ps[0]
        self.assertEqual((p["comp_min"], p["comp_max"]), (40 * 2080, 50 * 2080))
        self.assertTrue(p["remote"])
        self.assertEqual(p["posted"], "2026-12-06")
        self.assertIn("3+ years payroll", p["body"])
        q = ps[1]
        self.assertFalse(q["remote"])
        self.assertEqual((q["comp_min"], q["comp_max"], q["comp_source"]), (110000, 130000, "prose"))

    def test_workday(self):
        ps = ats.parse_workday(load("workday.json"), "initech/wd5/Careers", "Initech", today=date(2026, 12, 22))
        self.assertEqual(ps[0]["url"], "https://initech.wd5.myworkdayjobs.com/Careers/job/Columbus-OH/Senior-Accountant_R10042")
        self.assertEqual(ps[0]["posted"], "2026-12-19")
        self.assertEqual(ps[1]["posted"], "")              # "30+ Days Ago" has no real date
        self.assertTrue(ps[1]["remote"])
        self.assertFalse(ps[0]["remote"])

    def test_smartrecruiters(self):
        p = ats.parse_smartrecruiters(load("smartrecruiters.json"), "examplecorp", "Example Co")[0]
        self.assertEqual(p["url"], "https://jobs.smartrecruiters.com/examplecorp/744000012345678")
        self.assertEqual(p["location"], "Denver, CO, US")
        self.assertIs(p["remote"], False)
        self.assertEqual(p["posted"], "2026-12-10")

    def test_every_parser_emits_contract_keys(self):
        keys = {"company", "ats", "slug", "id", "title", "location", "remote", "url", "posted",
                "comp_min", "comp_max", "comp_currency", "comp_source", "body"}
        all_ps = (ats.parse_greenhouse(load("greenhouse_jobs.json"), "a", "A")
                  + ats.parse_ashby(load("ashby.json"), "a", "A") + ats.parse_lever(load("lever.json"), "a", "A")
                  + ats.parse_workday(load("workday.json"), "a/wd1/s", "A")
                  + ats.parse_smartrecruiters(load("smartrecruiters.json"), "a", "A"))
        for p in all_ps:
            self.assertEqual(set(p), keys)


class CompTest(unittest.TestCase):
    def test_k_range_with_en_dash(self):
        self.assertEqual(ats.parse_comp("$180K – $220K"), (180000, 220000, "USD"))

    def test_hourly(self):
        self.assertEqual(ats.parse_comp("Pay: $85 - $95 per hour")[:2], (85 * 2080, 95 * 2080))

    def test_monthly(self):
        self.assertEqual(ats.parse_comp("$9,000 to $11,000 per month")[:2], (108000, 132000))

    def test_missing(self):
        self.assertEqual(ats.parse_comp("Competitive salary and benefits."), (0, 0, ""))
        self.assertEqual(ats.parse_comp(""), (0, 0, ""))

    def test_range_beats_bonus_and_funding(self):
        text = "We raised $50 million. $10,000 signing bonus. Base: $120,000 - $140,000."
        self.assertEqual(ats.parse_comp(text), (120000, 140000, "USD"))

    def test_mixed_suffix_and_currency(self):
        self.assertEqual(ats.parse_comp("£60 - £75k"), (60000, 75000, "GBP"))

    def test_comp_str(self):
        p = ats.posting(comp_min=180000, comp_max=220000, comp_currency="USD", comp_source="prose")
        self.assertEqual(ats.comp_str(p), "~$180K-$220K")
        self.assertEqual(ats.comp_str(ats.posting()), "")


class FetchTest(unittest.TestCase):
    def test_board_404_raises_not_empty(self):
        with mock.patch.object(ats, "fetch_json", return_value=(404, None)):
            with self.assertRaises(ats.FetchError) as cm:
                ats.fetch_board({"ats": "greenhouse", "slug": "nope", "company": "Nope"})
        self.assertEqual(cm.exception.status, 404)

    def test_workday_pages_and_dedupes_terms(self):
        calls = []

        def fake(url, payload=None):
            calls.append(payload)
            return 200, load("workday.json")
        with mock.patch.object(ats, "fetch_json", fake):
            ps = ats.fetch_board({"ats": "workday", "slug": "initech/wd5/Careers", "company": "Initech"},
                                 terms=["accountant", "tax"])
        self.assertEqual(len(ps), 2)                       # same jobs from both terms, deduped
        self.assertEqual([c["searchText"] for c in calls], ["accountant", "tax"])

    def test_bad_workday_slug(self):
        with self.assertRaises(ats.FetchError):
            ats.fetch_board({"ats": "workday", "slug": "initech", "company": "Initech"})

    def test_slugs_are_url_encoded(self):
        urls = []

        def fake(url, payload=None):
            urls.append(url)
            return 200, {"jobs": []}
        with mock.patch.object(ats, "fetch_json", fake):
            ats.fetch_board({"ats": "greenhouse", "slug": "acme corp?x=1", "company": "Acme"})
            ats.fetch_board({"ats": "ashby", "slug": "glöbex", "company": "Globex"})
        self.assertEqual(urls[0], "https://boards-api.greenhouse.io/v1/boards/acme%20corp%3Fx%3D1/jobs")
        self.assertIn("/gl%C3%B6bex?", urls[1])

    def test_bad_url_becomes_fetch_error(self):
        with self.assertRaises(ats.FetchError):
            ats.fetch_json("https://example.test/a b\u00e9")      # real urlopen, fails before network
        with mock.patch("urllib.request.urlopen", side_effect=ats.http.client.InvalidURL("bad")):
            with self.assertRaises(ats.FetchError):
                ats.fetch_json("https://example.test/x")

    def test_workday_slug_parts_validated(self):
        for slug in ("init?ech/wd5/Careers", "initech/5/Careers", "initech/wd5/Car eers"):
            with self.assertRaises(ats.FetchError, msg=slug):
                ats.split_workday(slug)
        self.assertEqual(ats.split_workday("initech/WD12/Careers_2"), ("initech", "12", "Careers_2"))

    def test_workday_cap_warning(self):
        warns = []
        with mock.patch.object(ats, "fetch_json", lambda u, p=None: (200, dict(load("workday.json"), total=999))), \
                mock.patch.object(ats, "WD_MAX_PAGES", 1):
            ats.fetch_board({"ats": "workday", "slug": "initech/wd5/Careers", "company": "Initech"},
                            terms=["tax"], warnings=warns)
        self.assertEqual(warns, ["Workday initech: showing 2 of 999 for 'tax'"])

    def test_greenhouse_eu_routing(self):
        self.assertEqual(ats.gh_api("eu:acme"), "https://boards-api.eu.greenhouse.io/v1/boards/acme/jobs")
        p = ats.gh_job({"id": 7, "title": "T"}, "eu:acme", "Acme")
        self.assertEqual(p["url"], "https://job-boards.eu.greenhouse.io/acme/jobs/7")

    def test_retry_on_5xx_then_success(self):
        class Resp:
            status = 200

            def read(self):
                return b'{"jobs": []}'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        err = urllib.error.HTTPError("u", 503, "busy", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=[err, Resp()]) as op, \
                mock.patch.object(ats.time, "sleep"):
            self.assertEqual(ats.fetch_json("https://example.test/x"), (200, {"jobs": []}))
        req = op.call_args_list[0][0][0]
        self.assertTrue(req.get_header("User-agent").startswith("boulder/"))

    def test_timeouts_raise_after_retries(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")), \
                mock.patch.object(ats.time, "sleep"):
            with self.assertRaises(ats.FetchError):
                ats.fetch_json("https://example.test/x")

    def test_job_key(self):
        self.assertEqual(ats.job_key("https://job-boards.greenhouse.io/acme/jobs/4001001"), "4001001")
        self.assertEqual(ats.job_key("https://www.example.com/careers?gh_jid=4001001"), "4001001")
        self.assertEqual(ats.job_key("https://jobs.lever.co/x/A3BB189E-8BF9-3888-9912-ACE4E6543002/apply"),
                         "a3bb189e-8bf9-3888-9912-ace4e6543002")
        self.assertEqual(ats.job_key("https://t.wd5.myworkdayjobs.com/S/job/X/Senior_R1"), "senior_r1")


if __name__ == "__main__":
    unittest.main()
