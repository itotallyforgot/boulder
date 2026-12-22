import copy
import io
import unittest
from contextlib import redirect_stderr

from boulder import ats, config
from boulder import score as sc


def cfg_for(pack, **search):
    cfg = copy.deepcopy(config.DEFAULTS)
    cfg["_pack"] = config.load_pack(pack)
    for k in config.PACK_FALLBACK:
        cfg["search"][k] = list(cfg["_pack"].get(k, []))
    cfg["search"].update(search)
    return cfg


def job(title, **kw):
    return ats.posting(company=kw.pop("company", "Acme Corp"), title=title, **kw)


class ComponentTest(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg_for("accounting-finance", seniority_min="staff", remote="remote-first",
                           locations_ok=["Columbus"], comp_floor_base=100000)

    def test_skill_core_full_adjacent_half_none_gate(self):
        self.assertEqual(sc.score(job("Senior Accountant", remote=True), self.cfg)["parts"]["skill"], 30)
        self.assertEqual(sc.score(job("Payroll Specialist", remote=True), self.cfg)["parts"]["skill"], 15)
        r = sc.score(job("Office Coordinator", remote=True), self.cfg)
        self.assertEqual(r["parts"]["skill"], 0)
        self.assertIn("no domain match", r["gates_failed"])

    def test_comp_rules(self):
        def comp(lo, hi):
            return sc.score(job("Senior Accountant", remote=True, comp_min=lo, comp_max=hi,
                                comp_currency="USD"), self.cfg)
        self.assertEqual(comp(0, 0)["parts"]["comp"], 6)              # 25% of 25 when none posted
        self.assertEqual(comp(150000, 200000)["parts"]["comp"], 25)   # headroom >= 100% of floor
        self.assertEqual(comp(90000, 100000)["parts"]["comp"], 15)    # at floor: 60%
        self.assertEqual(comp(90000, 125000)["parts"]["comp"], 18)    # 25% headroom: 70%
        near = comp(70000, 85000)
        self.assertEqual(near["parts"]["comp"], 10)                   # within 20% under: 40%
        self.assertIn("near floor", near["flags"])
        below = comp(50000, 70000)
        self.assertEqual(below["parts"]["comp"], 0)
        self.assertIn("below floor", below["flags"])
        self.cfg["search"]["comp_floor_base"] = 0
        self.assertEqual(comp(50000, 70000)["parts"]["comp"], 25)

    def test_hourly_comp_compared_annualized(self):
        p = ats.set_comp(job("Senior Accountant", remote=True), ats.annualize(60, "per-hour-wage"),
                         ats.annualize(70, "hour"), "USD", "structured")
        self.assertEqual(p["comp_max"], 145600)
        self.assertNotIn("below floor", sc.score(p, self.cfg)["flags"])

    def test_mode(self):
        self.assertEqual(sc.score(job("Senior Accountant", remote=True), self.cfg)["parts"]["mode"], 20)
        local = job("Senior Accountant", remote=False, location="Columbus, OH")
        self.assertEqual(sc.score(local, self.cfg)["parts"]["mode"], 12)
        away = job("Senior Accountant", remote=False, location="Reno, NV")
        self.assertEqual(sc.score(away, self.cfg)["parts"]["mode"], 4)
        self.cfg["search"]["remote"] = "any"
        self.assertEqual(sc.score(local, self.cfg)["parts"]["mode"], 20)
        self.cfg["search"]["remote"] = "remote-only"
        self.assertTrue(sc.score(away, self.cfg)["gates_failed"])
        self.assertFalse(sc.score(local, self.cfg)["gates_failed"])
        unknown = sc.score(job("Senior Accountant", remote=None, location="2 Locations"), self.cfg)
        self.assertIn("mode unknown", unknown["flags"])
        self.assertFalse(unknown["gates_failed"])

    def test_scope_and_tier(self):
        r = sc.score(job("Controller", remote=True), self.cfg)
        self.assertEqual(r["level"], "controller")
        self.assertEqual(r["parts"]["scope"], round(15 * 0.85))
        self.assertEqual(r["parts"]["tier"], 6)
        self.cfg["search"]["tier_a_companies"] = ["acme corp"]
        self.assertEqual(sc.score(job("Controller", remote=True), self.cfg)["parts"]["tier"], 10)
        registry_a = dict(job("Controller", remote=True, company="Globex"), tier="A")
        self.assertEqual(sc.score(registry_a, self.cfg)["parts"]["tier"], 10)

    def test_total_is_sum_and_fit_str(self):
        r = sc.score(job("Senior Accountant", remote=True, comp_max=200000, comp_currency="USD"), self.cfg)
        self.assertEqual(r["total"], sum(r["parts"].values()))
        self.assertRegex(sc.fit_str(r), r"^\d+ \(Sk\d+ C\d+ M\d+ Sc\d+ T\d+\)$")
        self.assertTrue(r["reasons"])

    def test_seniority_gate(self):
        self.cfg["search"]["seniority_min"] = "senior"
        self.assertIn("below seniority_min senior",
                      sc.score(job("Staff Accountant", remote=True), self.cfg)["gates_failed"])
        self.assertFalse(sc.score(job("Accounting Manager", remote=True), self.cfg)["gates_failed"])


class TitleTest(unittest.TestCase):
    def test_accounting_ladder(self):
        lad = config.load_pack("accounting-finance")["seniority_ladder"]
        cases = {"Junior Bookkeeper": "entry", "Accountant": "staff", "Staff Accountant": "staff",
                 "Senior Accountant": "senior", "Tax Supervisor": "supervisor", "Accounting Manager": "manager",
                 "Senior Manager, Technical Accounting": "senior-manager", "Assistant Controller": "senior-manager",
                 "Director of Financial Reporting": "director", "Corporate Controller": "controller",
                 "VP, Finance": "vp", "CFO": "cfo"}
        for title, level in cases.items():
            self.assertEqual(sc.level_of(title, lad)["level"], level, title)

    def test_cyber_soc_veto(self):
        p = config.load_pack("cybersecurity")
        for t in ("SoC Design Verification Engineer", "System-on-Chip Architect", "Security Officer - Unarmed",
                  "Loss Prevention Associate", "Security Guard"):
            self.assertTrue(sc.matched(t, p["title_veto"]), t)
        for t in ("SOC Analyst II", "Chief Information Security Officer", "Senior Detection Engineer"):
            self.assertFalse(sc.matched(t, p["title_veto"]), t)
            self.assertTrue(sc.matched(t, p["domains_core"]), t)

    def test_word_boundaries(self):
        self.assertFalse(sc.matched("Syntax Engineer", ["tax"]))
        self.assertTrue(sc.matched("Tax Senior", ["tax"]))
        self.assertTrue(sc.matched("C++ Developer", [r"c\+\+ developer"]))
        self.assertTrue(sc.matched("Sr. Engineer", [r"sr\.?"]))

    def test_tech_ladder_and_veto(self):
        p = config.load_pack("tech")
        lad = p["seniority_ladder"]
        self.assertEqual(sc.level_of("Software Engineer", lad)["level"], "mid")
        self.assertEqual(sc.level_of("Junior Software Engineer", lad)["level"], "entry")
        self.assertEqual(sc.level_of("Senior Product Manager", lad)["level"], "senior")
        self.assertEqual(sc.level_of("Engineering Manager", lad)["level"], "staff")
        self.assertTrue(sc.matched("Sales Engineer", p["title_veto"]))
        self.assertTrue(sc.matched("Solutions Engineer", p["domains_adjacent"]))

    def test_unknown_seniority_name_falls_back(self):
        lad = config.load_pack("accounting-finance")["seniority_ladder"]
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(sc.seniority_index("mid-zzz", lad), 1)
        self.assertIn("isn't a rung", err.getvalue())

    def test_bad_regex_is_a_clear_error(self):
        with self.assertRaises(ValueError):
            sc.matched("x", ["(unclosed"])

    def test_packs_are_valid(self):
        for name in config.list_packs():
            p = config.load_pack(name)
            for key in ("name", "label", "domains_core", "domains_adjacent", "title_veto", "seniority_ladder",
                        "theme_tags", "story_archetypes", "credentials_note", "resume_notes", "seed_boards"):
                self.assertIn(key, p, (name, key))
            self.assertEqual(p["name"], name)
            self.assertTrue(6 <= len(p["theme_tags"]) <= 10, name)
            self.assertTrue(8 <= len(p["story_archetypes"]) <= 12, name)
            self.assertEqual(p["seed_boards"], [])
            for t in p["domains_core"] + p["domains_adjacent"] + p["title_veto"]:
                sc.matched("", [t])
            for lv in p["seniority_ladder"]:
                sc.matched("", lv["terms"])
                self.assertTrue(0 <= lv["scope"] <= 1)


if __name__ == "__main__":
    unittest.main()
