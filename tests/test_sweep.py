import argparse
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from boulder import ats, sweep

FIX = Path(__file__).parent / "fixtures" / "ats"

REGISTRY = """# Registry

| Company | ATS | Slug | Tier | Notes |
|---|---|---|---|---|
| Acme Corp | greenhouse | acme | A | |
| Globex | ashby | globex | B | |
| Initech | lever | initech | B | |
| Example Co | workday | TBD | B | find the tenant |
| Old Co | lever | DEAD | | gone |
"""

PIPELINE = """# Pipeline

| Company | Role | Channel | Fit | Comp | Mode | Notes | Status | Next action | Sourced |
|---|---|---|---|---|---|---|---|---|---|
| Acme Corp | [Tax Manager](https://job-boards.greenhouse.io/acme/jobs/4001005) | Sweep | 60 (Sk30 C6 M20 Sc10 T6) | - | Remote | team A \\| team B | Watch\\| waiting on referral | Ask Jordan's friend | 2026-12-01 |
| Globex | [Old Role](https://jobs.ashbyhq.com/globex/11111111-2222-3333-4444-555555555555) | Sweep | 50 | - | Remote | | Sourced | Review JD | 2026-11-01 |
"""


def fixture(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def fake_fetch(url, payload=None):
    routes = [("boards/acme/jobs/4001001", "greenhouse_job.json"), ("boards/acme/jobs", "greenhouse_jobs.json"),
              ("job-board/globex", "ashby.json"), ("postings/initech", "lever.json")]
    for frag, name in routes:
        if frag in url:
            return 200, fixture(name)
    return 404, None


class SweepCase(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.vault)
        (self.vault / "sweeps").mkdir()
        (self.vault / "applications").mkdir()
        (self.vault / "sweeps" / "registry.md").write_text(REGISTRY, encoding="utf-8")
        (self.vault / "applications" / "pipeline.md").write_text(PIPELINE, encoding="utf-8")
        self.write_cfg()

    def write_cfg(self, pack="accounting-finance", **search):
        s = {"seniority_min": "staff", "remote": "remote-first", "locations_ok": ["Columbus"],
             "countries_ok": ["US"], "comp_floor_base": 100000, "threshold": 65, "max_results": 25}
        s.update(search)
        (self.vault / "boulder.json").write_text(json.dumps({"name": "Jordan Example", "pack": pack, "search": s}),
                                                 encoding="utf-8")

    def sweep(self, *argv, fetch=fake_fetch):
        p = argparse.ArgumentParser()
        p.add_argument("--vault")
        sweep.add_parser(p.add_subparsers())
        args = p.parse_args(["--vault", str(self.vault), "sweep"] + list(argv))
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(ats, "fetch_json", fetch), mock.patch.object(ats.time, "sleep"), \
                redirect_stdout(out), redirect_stderr(err):
            code = args.func(args)
        return code, out.getvalue(), err.getvalue()


class SweepTest(SweepCase):
    def test_zero_postings_exits_3(self):
        code, out, err = self.sweep(fetch=lambda url, payload=None: (404, None))
        self.assertEqual(code, 3)
        self.assertIn("ZERO POSTINGS", err)
        self.assertNotIn("| # |", out)

    def test_all_empty_boards_exit_3(self):
        empty = {"jobs": []}
        code, _, err = self.sweep(fetch=lambda url, payload=None: (200, [] if "lever" in url else empty))
        self.assertEqual(code, 3)
        self.assertIn("Empty: Acme Corp, Globex, Initech", err)

    def test_general_pack_without_domains_exits_2(self):
        self.write_cfg(pack="general")
        code, _, err = self.sweep()
        self.assertEqual(code, 2)
        self.assertIn("domains_core", err)

    def test_report(self):
        code, out, err = self.sweep()
        self.assertEqual(code, 0, err)
        self.assertIn("Boards 3/3 ok. Postings pulled: 10.", out)
        self.assertIn("Funnel: 10 pulled -> ", out)
        self.assertIn("| # | Company | Role | Fit | Comp | Mode | Location | Posted | Flags |", out)
        near = out.split("Near misses (within 15 of 65):")[1].split("Legend:")[0]
        self.assertIn("[Payroll Specialist II]", near)            # below threshold, still visible
        self.assertNotIn("[Payroll Specialist II]", out.split("Near misses")[0])
        self.assertIn("Legend:", out)
        self.assertNotIn("Tax Manager", out)                      # already in pipeline (escaped \| row)
        self.assertNotIn("London", out)                           # country gate
        self.assertNotIn("Financial Advisor", out)
        self.assertNotIn("Unlisted", out)
        # one Senior Accountant row, the remote copy, flagged as merged
        self.assertEqual(out.count("[Senior Accountant]"), 1)
        self.assertIn("[Senior Accountant](https://job-boards.greenhouse.io/acme/jobs/4001001)", out)
        self.assertIn("after JD residency checks", out)            # Controller: residency outside locations_ok, gated

    def test_onsite_outside_locations_gated_unless_any(self):
        code, out, _ = self.sweep()
        self.assertNotIn("2 regional copies", out)               # out-of-area copies gated before merge
        self.write_cfg(remote="any")
        code, out, err = self.sweep()
        self.assertEqual(code, 0, err)
        self.assertIn("2 regional copies", out)                   # willing to relocate: copies merge
        self.assertIn("Remote (limited)", out)                    # residency clause: kept, scored as onsite, flagged
        self.assertIn("residency: must reside in one of the following states", out)

    def test_body_fetch_fills_prose_comp_for_top_n(self):
        code, out, _ = self.sweep("--body", "10")
        self.assertEqual(code, 0)
        self.assertIn("$110K-$140K", out)                         # Greenhouse pay_input_ranges

    def test_cap_prints_dropped_count(self):
        self.write_cfg(max_results=1, threshold=0)
        code, out, _ = self.sweep()
        self.assertEqual(code, 0)
        self.assertRegex(out, r"Showing 1 \(\d+ cut by max_results 1\)")
        self.assertIn("cut by max_results. Raise search.max_results", out)

    def test_failed_board_reported(self):
        def flaky(url, payload=None):
            if "globex" in url:
                raise ats.FetchError("TimeoutError after 3 tries: timed out")
            return fake_fetch(url, payload)
        code, out, _ = self.sweep(fetch=flaky)
        self.assertEqual(code, 0)
        self.assertIn("Boards 2/3 ok", out)
        self.assertIn("Failed: Globex (TimeoutError", out)

    def test_append_writes_valid_rows_and_skips_duplicates(self):
        code, _, err = self.sweep("--append")
        self.assertEqual(code, 0)
        path = self.vault / "applications" / "pipeline.md"
        rows = sweep.read_table(path, sweep.PIPELINE_HEADER)
        new = [r for r in rows if r["Sourced"] != "2026-12-01" and r["Sourced"] != "2026-11-01"]
        self.assertTrue(new)
        for r in new:
            self.assertEqual(r["Status"], "Sourced")
            self.assertRegex(r["Role"], r"^\[.+\]\(https://\S+\)$")
            self.assertRegex(r["Fit"], r"^\d+ \(Sk\d+ C\d+ M\d+ Sc\d+ T\d+\)$")
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("| ") and "---" not in line:
                self.assertEqual(len(sweep.split_row(line)), 10, line)
        self.assertEqual(rows[0]["Notes"], "team A | team B")     # existing escaped row untouched
        before = path.read_text(encoding="utf-8")
        code, _, err = self.sweep("--append")
        self.assertIn("added 0 row(s)", err)
        self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_append_dedup_is_exact_not_substring(self):
        it = {"posting": ats.posting(company="Acme Corp", ats="greenhouse", title="Senior Accountant",
                                     url="https://job-boards.greenhouse.io/acme/jobs/1234567"),
              "flags": [], "score": {"total": 80, "flags": [], "parts": {}}}
        path = self.vault / "applications" / "pipeline.md"
        path.write_text(PIPELINE.replace("acme/jobs/4001005", "acme/jobs/12345678"), encoding="utf-8")
        with mock.patch.object(sweep.scoring, "fit_str", return_value="80 (Sk30 C20 M20 Sc5 T5)"):
            self.assertEqual(sweep.append_pipeline(self.vault, [it], "2026-12-22"), (1, 0))
            self.assertEqual(sweep.append_pipeline(self.vault, [it], "2026-12-22"), (0, 1))

    def test_workday_cap_warning_in_header(self):
        (self.vault / "sweeps" / "registry.md").write_text(
            REGISTRY + "| Initech WD | workday | initech/wd5/Careers | B | |\n", encoding="utf-8")

        def fetch(url, payload=None):
            if "myworkdayjobs" in url:
                return 200, dict(fixture("workday.json"), total=250)
            return fake_fetch(url, payload)
        with mock.patch.object(ats, "WD_MAX_PAGES", 1):
            code, out, _ = self.sweep(fetch=fetch)
        self.assertEqual(code, 0)
        self.assertRegex(out.split("\n\n")[1], r"Warnings: Workday initech: showing \d+ of 250 for '\w+'")

    def test_unrecognized_country_warns(self):
        self.write_cfg(countries_ok=["Narnia", "US"])
        code, _, err = self.sweep()
        self.assertIn("countries_ok: 'Narnia'", err)

    def test_append_creates_table_when_missing(self):
        (self.vault / "applications" / "pipeline.md").unlink()
        self.sweep("--append")
        text = (self.vault / "applications" / "pipeline.md").read_text(encoding="utf-8")
        self.assertIn("| Company | Role | Channel | Fit | Comp | Mode | Notes | Status | Next action | Sourced |", text)

    def test_full_lists_still_live(self):
        code, out, _ = self.sweep("--full")
        self.assertIn("STILL LIVE (open pipeline rows seen in today's feeds): 1", out)
        self.assertIn("Tax Manager", out.split("STILL LIVE")[1])
        self.assertIn("Not seen in today's feeds", out)
        self.assertIn("Old Role", out.split("Not seen")[1])

    def test_write_and_json(self):
        self.sweep("--write")
        self.sweep("--write")
        logs = sorted(p.name for p in (self.vault / "sweeps" / "logs").iterdir())
        self.assertEqual(len(logs), 2)
        self.assertTrue(logs[1].endswith("-sweep-2.md") or logs[0].endswith("-sweep-2.md"))
        code, out, _ = self.sweep("--json")
        data = json.loads(out)
        self.assertEqual(data["pulled"], 10)
        self.assertIn("score", data["shown"][0])

    def test_company_filter(self):
        code, out, _ = self.sweep("--company", "initech")
        self.assertIn("Boards 1/1 ok", out)
        code, _, err = self.sweep("--company", "Nobody Inc")
        self.assertEqual(code, 2)


class HelperTest(unittest.TestCase):
    def test_split_row_honors_escape(self):
        self.assertEqual(sweep.split_row("| a | b \\| c | d |"), ["a", "b | c", "d"])

    def test_country_detection(self):
        home = {"US"}
        self.assertTrue(sweep.country_ok("Remote - US", home))
        self.assertTrue(sweep.country_ok("Remote", home))
        self.assertTrue(sweep.country_ok("New York, NY; London", home))
        self.assertTrue(sweep.country_ok("San Jose, CA", home))
        self.assertFalse(sweep.country_ok("Remote - Canada", home))
        self.assertFalse(sweep.country_ok("Dublin, Ireland", home))
        self.assertFalse(sweep.country_ok("Remote, EMEA", home))
        self.assertTrue(sweep.country_ok("Remote - Worldwide", home))

    def test_residency(self):
        s = {"locations_ok": ["Columbus"], "countries_ok": ["US"]}
        self.assertIsNone(sweep.residency_limit("Work from anywhere.", s))
        self.assertTrue(sweep.residency_limit("You must reside in Texas or Florida.", s)[0])
        self.assertFalse(sweep.residency_limit("You must reside in Columbus, OH or Texas.", s)[0])
        self.assertFalse(sweep.residency_limit("Candidates must be located in the United States.", s)[0])
        self.assertTrue(sweep.residency_limit("You must be based in Canada.", s)[0])
        self.assertIsNone(sweep.residency_limit("Must live near one of our approved hiring hubs.", s)[0])

    def test_country_names_map_to_codes(self):
        for name, code in (("Germany", "DE"), ("United States", "US"), ("U.S.", "US"), ("USA", "US"),
                           ("United States of America", "US"), ("India", "IN"), ("us", "US")):
            self.assertEqual(sweep.country_codes([name]), ({code}, []), name)
        self.assertEqual(sweep.country_codes(["Narnia"]), (set(), ["Narnia"]))
        self.assertTrue(sweep.country_ok("Berlin, Germany", sweep.home_countries({"countries_ok": ["Germany"]})))

    def test_foreign_city_with_state_abbreviation(self):
        self.assertEqual(sweep.countries_in("Toronto, CA"), {"CA"})
        self.assertEqual(sweep.countries_in("Bengaluru, IN"), {"IN"})
        self.assertEqual(sweep.countries_in("Indianapolis, IN"), {"US"})
        self.assertFalse(sweep.country_ok("Toronto, CA", {"US"}))

    def test_residency_home_country_is_not_a_limit(self):
        s = {"locations_ok": [], "countries_ok": ["US"]}
        self.assertFalse(sweep.residency_limit(
            "You must reside in the United States; we are unable to hire in Alaska or Hawaii.", s)[0])
        self.assertFalse(sweep.residency_limit(
            "You must be located in the US. We also have offices in New York and Austin.", s)[0])
        self.assertTrue(sweep.residency_limit(
            "You must reside in one of the following states:\n- Texas\n- Florida", s)[0])

    def test_search_terms(self):
        s = {"domains_core": ["software engineer(?:ing)?", r"(?:backend|frontend) engineer", "fp ?& ?a", "soc"]}
        self.assertEqual(sweep.search_terms(s), ["software", "backend", "soc"])


if __name__ == "__main__":
    unittest.main()
