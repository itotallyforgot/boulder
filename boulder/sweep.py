"""`sweep`: registry -> fetch -> filter -> dedupe -> score -> report."""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from boulder import ats, config
from boulder import score as scoring

PIPELINE_HEADER = ["Company", "Role", "Channel", "Fit", "Comp", "Mode", "Notes", "Status",
                   "Next action", "Sourced"]
PIPELINE_STATUSES = ("Sourced", "Reviewing", "Watch", "Hold", "Apply", "Pass", "Closed")
OPEN_STATUSES = ("Sourced", "Reviewing", "Watch")
NEAR_MISS = 15
WORKERS = 8


# ---------------------------------------------------------------- markdown tables

SEP = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def split_row(line):
    """Cells of one markdown table row. Honors the \\| escape."""
    cells = re.split(r"(?<!\\)\|", line.strip())
    if cells and not cells[0].strip():
        cells = cells[1:]
    if cells and not cells[-1].strip():
        cells = cells[:-1]
    return [c.strip().replace("\\|", "|") for c in cells]


def esc(cell):
    return str(cell).replace("\n", " ").replace("|", "\\|")


def read_table(path, required):
    """Rows (dicts keyed by header name) from every table in path whose header has `required`."""
    p = Path(path)
    if not p.is_file():
        return []
    lines = p.read_text(encoding="utf-8-sig").splitlines()
    rows, header = [], None
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            header = None
            continue
        if header is None:
            if i + 1 < len(lines) and SEP.match(lines[i + 1]):
                cells = split_row(line)
                header = cells if all(r in cells for r in required) else []
            continue
        if SEP.match(line) or not header:
            continue
        cells = split_row(line)
        rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return rows


def append_rows(path, header, rows, title):
    """Append rows (lists of cells) to the first table in path with this header.
    Creates the file or the table when missing. Returns the number of rows written."""
    path = Path(path)
    for r in rows:
        if len(r) != len(header):
            raise ValueError("refusing to write a %d-cell row into a %d-column table" % (len(r), len(header)))
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.is_file() else ["# " + title, ""]
    new = ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    at = None
    for i, line in enumerate(lines):
        if line.strip().startswith("|") and split_row(line) == header and i + 1 < len(lines) \
                and SEP.match(lines[i + 1]):
            at = i + 2
            while at < len(lines) and lines[at].strip().startswith("|"):
                at += 1
            break
    if at is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + new
    else:
        lines[at:at] = new
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(new)


def role_link(cell):
    """'[title](url)' -> (title, url); plain text -> (text, '')."""
    m = re.match(r"\s*\[(.*?)\]\((\S+?)\)", cell or "")
    return (m.group(1), m.group(2)) if m else ((cell or "").strip(), "")


# ---------------------------------------------------------------- geography

US_NAMES = ("alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|hawaii|"
            "idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|"
            "michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new hampshire|new jersey|"
            "new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|"
            "rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|"
            "west virginia|wisconsin|wyoming|district of columbia|san francisco|bay area|seattle|austin|"
            "boston|chicago|los angeles|denver|atlanta|dallas|houston|miami|nyc|phoenix|philadelphia|"
            "san diego|san jose|minneapolis|salt lake city|raleigh|pittsburgh|detroit|nashville")
US_ABBR = ("AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|"
           "NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC")
US_NAME_RX = re.compile(r"(?<![a-z])(?:%s)(?![a-z])" % US_NAMES, re.I)
US_ABBR_RX = re.compile(r",\s*(?:%s)\b" % US_ABBR)
US_COUNTRY = re.compile(r"(?i:united states)|\bU\.S\.(?:A\.)?|\bUSA?\b")
FOREIGN = {
    "CA": "canada|toronto|vancouver|montreal|ottawa|calgary|ontario|quebec|british columbia|alberta|waterloo",
    "GB": "united kingdom|uk|england|scotland|wales|london|manchester|edinburgh|belfast",
    "IE": "ireland|dublin|cork", "DE": "germany|berlin|munich|hamburg|frankfurt",
    "FR": "france|paris", "NL": "netherlands|amsterdam|rotterdam", "ES": "spain|madrid|barcelona",
    "PT": "portugal|lisbon|porto", "PL": "poland|warsaw|krakow|wroclaw", "IT": "italy|milan|rome",
    "SE": "sweden|stockholm", "DK": "denmark|copenhagen", "NO": "norway|oslo", "FI": "finland|helsinki",
    "CH": "switzerland|zurich|geneva", "AT": "austria|vienna", "BE": "belgium|brussels",
    "CZ": "czech|prague", "RO": "romania|bucharest", "UA": "ukraine|kyiv", "IL": "israel|tel aviv",
    "IN": "india|bengaluru|bangalore|hyderabad|pune|chennai|gurgaon|gurugram|noida|mumbai|delhi",
    "SG": "singapore", "JP": "japan|tokyo", "KR": "korea|seoul", "CN": "china|shanghai|beijing|shenzhen",
    "HK": "hong kong", "TW": "taiwan|taipei", "PH": "philippines|manila", "AU": "australia|sydney|melbourne",
    "NZ": "new zealand|auckland", "BR": "brazil|sao paulo|são paulo", "MX": "mexico|ciudad de méxico",
    "AR": "argentina|buenos aires", "CO": "colombia|bogota|bogotá|medellin", "CR": "costa rica",
    "ZA": "south africa|cape town|johannesburg", "AE": "united arab emirates|uae|dubai|abu dhabi",
}
FOREIGN_RX = {k: re.compile(r"(?<![a-z])(?:%s)(?![a-z])" % v, re.I) for k, v in FOREIGN.items()}
_EU = {"GB", "IE", "DE", "FR", "NL", "ES", "PT", "PL", "IT", "SE", "DK", "NO", "FI", "CH", "AT", "BE",
       "CZ", "RO", "UA"}
_APAC = {"IN", "SG", "JP", "KR", "CN", "HK", "TW", "PH", "AU", "NZ"}
_LATAM = {"BR", "MX", "AR", "CO", "CR"}
REGIONS = [
    (re.compile(r"\b(?:worldwide|global|anywhere)\b", re.I), {"*"}),
    (re.compile(r"\bemea\b", re.I), _EU | {"IL", "AE", "ZA"}),
    (re.compile(r"\beurope\b", re.I), _EU),
    (re.compile(r"\b(?:apac|asia)\b", re.I), _APAC),
    (re.compile(r"\b(?:latam|latin america|south america)\b", re.I), _LATAM),
    (re.compile(r"\bnorth america\b", re.I), {"US", "CA", "MX"}),
    (re.compile(r"\bamericas\b", re.I), {"US", "CA"} | _LATAM),
]
ALIASES = {"USA": "US", "U.S.": "US", "U.S.A.": "US", "UNITED STATES": "US",
           "UNITED STATES OF AMERICA": "US", "UK": "GB", "UNITED KINGDOM": "GB", "CANADA": "CA"}


def country_codes(values):
    """countries_ok entries -> (codes, unrecognized). Takes codes (US, DE) or names (Germany)."""
    codes, unknown = set(), []
    for c in values or []:
        v = str(c).strip()
        up = v.upper()
        if up in ALIASES:
            codes.add(ALIASES[up])
        elif up == "US" or up in FOREIGN:
            codes.add(up)
        else:
            hit = {k for k, rx in FOREIGN_RX.items() if rx.fullmatch(v)}
            if hit:
                codes |= hit
            elif re.fullmatch(r"[A-Za-z]{2}", v):
                codes.add(up)       # an ISO code we have no place names for; keep it
            else:
                unknown.append(v)
    return codes, unknown


def home_countries(s):
    return country_codes(s.get("countries_ok"))[0]


def us_place(text):
    """A US state or city named. ', CA' / ', IN' count only when no foreign place matched."""
    t = text or ""
    if US_NAME_RX.search(t):
        return True
    return bool(US_ABBR_RX.search(t)) and not any(rx.search(t) for rx in FOREIGN_RX.values())


def countries_in(text):
    """Country codes a location string names. Empty set = no country stated."""
    found = set()
    if us_place(text) or US_COUNTRY.search(text or ""):
        found.add("US")
    for code, rx in FOREIGN_RX.items():
        if rx.search(text or ""):
            found.add(code)
    for rx, codes in REGIONS:
        if rx.search(text or ""):
            found |= codes
    return found


def country_ok(location, home):
    codes = countries_in(location)
    return not home or not codes or "*" in codes or bool(codes & home)


RESIDENCY = re.compile(
    r"must (?:reside|live|be located|be based)|reside in one of|residency (?:is )?required"
    r"|(?:located|based) (?:in|within) one of|approved (?:hiring )?(?:hubs?|locations?|states?)"
    r"|hiring hubs?|only (?:considering|hiring|accepting) (?:candidates|applicants) (?:who (?:reside|live)|in|located|based)"
    r"|(?:eligible|able) to work (?:from|in) (?:the following|one of)|open to candidates (?:in|located)", re.I)


CLAUSE_END = re.compile(r"[.!?](?=\s+[A-Z])|[;\n]")
LISTY = re.compile(r"one of|the following|:\s*$", re.I)


def residency_limit(body, s):
    """None when the JD has no residency clause. Otherwise (limited, snippet) where limited is
    True (clause names places outside locations_ok), False (it's fine) or None (can't tell).

    The clause runs to the end of its sentence ("must reside in the US; we can't hire in Alaska"
    stops at the semicolon), or the next 400 chars when it introduces a list."""
    m = RESIDENCY.search(body or "")
    if not m:
        return None
    win = body[m.start():m.start() + 400]
    snippet = re.sub(r"\s+", " ", win[:120]).strip()
    end = CLAUSE_END.search(win, len(m.group(0)))
    clause = win[:end.end()] if end else win
    if LISTY.search(clause):
        clause = win
    if place_ok(clause, s):
        return False, snippet
    home, codes = home_countries(s), countries_in(clause)
    if "US" in home and us_place(clause):
        return True, snippet
    if codes and not (codes & home) and "*" not in codes:
        return True, snippet
    if codes:
        return False, snippet
    return None, snippet


def place_ok(text, s):
    return bool(scoring.place_match(text, s.get("locations_ok")))


# ---------------------------------------------------------------- normalizing

def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def norm_title(t):
    t = re.sub(r"\([^)]*\)|\[[^]]*\]", " ", (t or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def tracked(vault):
    """(job keys, (company, title) pairs) already in pipeline.md or tracker.md."""
    keys, titles = set(), set()
    for name in ("pipeline.md", "tracker.md"):
        for r in read_table(Path(vault) / "applications" / name, ["Company", "Role"]):
            title, url = role_link(r["Role"])
            if url:
                keys.add(ats.job_key(url))
            titles.add((norm(r["Company"]), norm_title(title)))
    return keys, titles


def loc_rank(p, s, home):
    """Which regional copy of one posting to keep. Lower is better."""
    codes = countries_in(p["location"])
    if p["remote"] and codes & home:
        return 0
    if p["remote"] and not codes:
        return 1
    if place_ok(p["location"], s):
        return 2
    if codes & home:
        return 3
    return 4


def merge_regional(items, s, home):
    groups = {}
    for it in items:
        p = it["posting"]
        groups.setdefault((norm(p["company"]), norm_title(p["title"])), []).append(it)
    out = []
    for g in groups.values():
        g.sort(key=lambda it: loc_rank(it["posting"], s, home))
        if len(g) > 1:
            g[0]["flags"].append("%d regional copies" % len(g))
        out.append(g[0])
    return out


def search_terms(s):
    """Single search words for Workday, one per core domain term."""
    out = []
    for t in s.get("domains_core") or []:
        words = re.findall(r"[a-z][a-z+#]{2,}", t.lower())
        if words and words[0] not in out:
            out.append(words[0])
    return out[:ats.WD_MAX_TERMS]


# ---------------------------------------------------------------- pipeline

def boards_for(vault, cfg, use_seeds):
    """(boards, skipped notes). Registry rows first, then pack seeds not already listed."""
    boards, notes, seen = [], [], set()
    rows = read_table(Path(vault) / "sweeps" / "registry.md", ["Company", "ATS", "Slug"])
    seeds = [{"Company": b.get("company", ""), "ATS": b.get("ats", ""), "Slug": b.get("slug", ""),
              "Tier": b.get("tier", "")} for b in cfg["_pack"].get("seed_boards") or []] if use_seeds else []
    for r in rows + seeds:
        slug = (r.get("Slug") or "").strip("` ")
        name = (r.get("ATS") or "").strip().lower()
        if not slug or slug.upper() in ("TBD", "DEAD"):
            continue
        if name not in ats.ATS_NAMES:
            notes.append("%s: unknown ATS %r" % (r.get("Company"), r.get("ATS")))
            continue
        if (name, slug.lower()) in seen:
            continue
        seen.add((name, slug.lower()))
        boards.append({"company": r.get("Company") or slug, "ats": name, "slug": slug,
                       "tier": (r.get("Tier") or "").strip()})
    return boards, notes


def fetch_all(boards, terms):
    def one(b):
        b["warnings"] = []
        try:
            return b, ats.fetch_board(b, terms, b["warnings"]), ""
        except ats.FetchError as e:
            return b, None, str(e)
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        return list(ex.map(one, boards))


def mode_str(p, limited=False):
    if p["remote"] is True:
        return "Remote (limited)" if limited else "Remote"
    if p["remote"] is None:
        return "?"
    return "Hybrid" if "hybrid" in p["location"].lower() else "Onsite"


def run(args):
    vault = config.vault_from_args(args)
    cfg = config.load(vault)
    s = cfg["search"]
    if not s.get("domains_core") and not s.get("domains_adjacent"):
        print("No domain terms to match titles against. Set search.domains_core (and optionally "
              "domains_adjacent) in %s, or switch to a pack that ships them. The general pack "
              "ships none on purpose." % (Path(vault) / config.CONFIG_NAME), file=sys.stderr)
        return 2
    try:
        for key in ("domains_core", "domains_adjacent", "title_veto"):
            scoring.matched("", s.get(key))
        for lv in cfg["_pack"].get("seniority_ladder") or []:
            scoring.matched("", lv.get("terms"))
    except ValueError as e:
        print("config error: %s" % e, file=sys.stderr)
        return 2

    for v in country_codes(s.get("countries_ok"))[1]:
        print("WARN countries_ok: %r isn't a country Boulder knows; use a two-letter code like US, "
              "GB, DE" % v, file=sys.stderr)
    boards, notes = boards_for(vault, cfg, not args.no_seeds)
    if args.company:
        boards = [b for b in boards if norm(b["company"]) == norm(args.company)]
        if not boards:
            print("No board named %r in sweeps/registry.md or the pack seeds. Add one with "
                  "`boulder probe \"%s\" --append`." % (args.company, args.company), file=sys.stderr)
            return 2
    if not boards:
        print("No boards to sweep. Add rows to sweeps/registry.md (find slugs with "
              "`boulder probe <company or careers URL> --append`).", file=sys.stderr)
        return 2

    results = fetch_all(boards, search_terms(s))
    report = build(results, cfg, vault, args, notes)
    if report is None:
        return 3
    text = render(report)
    if args.full:
        text += "\n" + still_live(vault, report["all_keys"])
    if args.json:
        out = {k: v for k, v in report.items() if k != "all_keys"}
        print(json.dumps(out, indent=2, default=str))
    else:
        print(text)
    if args.write:
        logs = Path(vault) / "sweeps" / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        path, n = logs / ("%s-sweep.md" % report["date"]), 2
        while path.exists():
            path, n = logs / ("%s-sweep-%d.md" % (report["date"], n)), n + 1
        path.write_text(text + "\n", encoding="utf-8")
        print("wrote %s" % path, file=sys.stderr)
    if args.append:
        added, skipped = append_pipeline(vault, report["shown"], report["date"])
        print("pipeline.md: added %d row(s), skipped %d already present" % (added, skipped), file=sys.stderr)
    return 0


def build(results, cfg, vault, args, notes, today=None):
    """Filter, dedupe, score. Returns the report dict, or None when nothing was fetched."""
    s = cfg["search"]
    ladder = cfg["_pack"].get("seniority_ladder") or []
    today = (today or date.today()).isoformat()
    ok = [(b, ps) for b, ps, err in results if ps is not None]
    failed = ["%s (%s)" % (b["company"], err) for b, ps, err in results if ps is None] + notes
    empty = [b["company"] for b, ps in ok if not ps]
    warnings = [w for b, _, _ in results for w in b.get("warnings") or []]
    postings = []
    for b, ps in ok:
        for p in ps:
            p["tier"] = b.get("tier", "")
            postings.append(p)
    if not postings:
        print("\n!!! ZERO POSTINGS FETCHED from %d board(s). This is a fetch problem, not an empty "
              "market. Failed: %s. Empty: %s. Check your network and slugs (`boulder probe`), then "
              "rerun.\n" % (len(results), "; ".join(failed) or "none", ", ".join(empty) or "none"),
              file=sys.stderr)
        return None

    home = home_countries(s)
    excl = {norm(c) for c in s.get("exclude_companies") or []}
    min_idx = scoring.seniority_index(s.get("seniority_min"), ladder)
    keys, titles = tracked(vault)
    funnel = [("pulled", len(postings))]
    keep = [p for p in postings if scoring.matched(p["title"], s.get("domains_core"))
            or scoring.matched(p["title"], s.get("domains_adjacent"))]
    funnel.append(("domain match", len(keep)))
    keep = [p for p in keep if scoring.level_index(p["title"], ladder) >= min_idx]
    funnel.append(("seniority", len(keep)))
    keep = [p for p in keep if not scoring.matched(p["title"], s.get("title_veto"))]
    funnel.append(("not vetoed", len(keep)))
    keep = [p for p in keep if norm(p["company"]) not in excl]
    funnel.append(("not excluded", len(keep)))
    keep = [p for p in keep if country_ok(p["location"], home)]
    funnel.append(("in country", len(keep)))
    keep = [p for p in keep if not scoring.mode_part(p, s)[1]]
    funnel.append(("location ok", len(keep)))
    keep = [p for p in keep if ats.job_key(p["url"]) not in keys
            and (norm(p["company"]), norm_title(p["title"])) not in titles]
    funnel.append(("not already tracked", len(keep)))
    items = merge_regional([{"posting": p, "flags": []} for p in keep], s, home)
    funnel.append(("unique", len(items)))

    for it in items:
        rescore(it, cfg)
    items.sort(key=lambda it: (-it["score"]["total"], it["posting"]["posted"] or ""))
    body_n = max(int(getattr(args, "body", 0) or 0), 0)
    if body_n:
        def grab(it):
            try:
                ats.fetch_body(it["posting"])
            except ats.FetchError as e:
                it["flags"].append("JD fetch failed: %s" % e)
            return it
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            list(ex.map(grab, items[:body_n]))
    for it in items:
        if it["posting"]["body"]:
            rescore(it, cfg)
    before = len(items)
    items = [it for it in items if not it["score"]["gates_failed"]]
    if len(items) != before:
        funnel.append(("after JD residency checks", len(items)))
    items.sort(key=lambda it: -it["score"]["total"])

    threshold, cap = int(s.get("threshold") or 0), int(s.get("max_results") or 25)
    passing = [it for it in items if it["score"]["total"] >= threshold]
    near = [it for it in items if threshold - NEAR_MISS <= it["score"]["total"] < threshold]
    funnel.append(("at or above %d" % threshold, len(passing)))
    return {"date": today, "pack": cfg["_pack"].get("name", ""), "threshold": threshold,
            "boards_ok": len(ok), "boards_total": len(results), "failed": failed, "empty": empty,
            "warnings": warnings,
            "pulled": len(postings), "funnel": funnel, "shown": passing[:cap],
            "cut_by_cap": max(len(passing) - cap, 0), "max_results": cap, "near_misses": near,
            "weights": cfg["weights"], "all_keys": {ats.job_key(p["url"]) for p in postings}}


def rescore(it, cfg):
    """Score one item, applying any residency clause found in its JD body."""
    p, s = it["posting"], cfg["search"]
    it["flags"] = [f for f in it["flags"] if not f.startswith("residency")]
    it["limited"] = False
    scored = p
    lim = residency_limit(p["body"], s) if p["body"] else None
    if lim and p["remote"]:
        if lim[0] is True:
            it["limited"] = True
            it["flags"].append("residency: %s" % lim[1])
            scored = dict(p, remote=False)
        elif lim[0] is None:
            it["flags"].append("residency clause, check JD: %s" % lim[1])
    it["score"] = scoring.score(scored, cfg)


def row_cells(n, it):
    p, r = it["posting"], it["score"]
    title = p["title"].replace("[", "(").replace("]", ")")
    flags = it["flags"] + r["flags"]
    return [str(n), p["company"], "[%s](%s)" % (title, p["url"]), scoring.fit_str(r), ats.comp_str(p) or "-",
            mode_str(p, it.get("limited")), p["location"] or "-", p["posted"] or "-", "; ".join(flags)]


def render(rep):
    w = rep["weights"]
    lines = ["## Sweep %s (pack: %s)" % (rep["date"], rep["pack"] or "-"), ""]
    head = "Boards %d/%d ok. Postings pulled: %d." % (rep["boards_ok"], rep["boards_total"], rep["pulled"])
    if rep["failed"]:
        head += " Failed: %s." % "; ".join(rep["failed"])
    if rep["empty"]:
        head += " Returned 200 with zero jobs: %s." % ", ".join(rep["empty"])
    if rep.get("warnings"):
        head += " Warnings: %s." % "; ".join(rep["warnings"])
    lines += [head, "",
              "Funnel: " + " -> ".join("%d %s" % (n, label) for label, n in rep["funnel"]) +
              ". Showing %d (%d cut by max_results %d)." % (len(rep["shown"]), rep["cut_by_cap"], rep["max_results"]),
              ""]
    if rep["shown"]:
        lines += ["| # | Company | Role | Fit | Comp | Mode | Location | Posted | Flags |",
                  "|---|---|---|---|---|---|---|---|---|"]
        lines += ["| " + " | ".join(esc(c) for c in row_cells(i, it)) + " |"
                  for i, it in enumerate(rep["shown"], 1)]
    else:
        lines.append("No roles at or above the threshold (%d) today." % rep["threshold"])
    if rep["cut_by_cap"]:
        lines += ["", "%d more passed the threshold but were cut by max_results. Raise search.max_results "
                      "to see them." % rep["cut_by_cap"]]
    lines += ["", "Near misses (within %d of %d):" % (NEAR_MISS, rep["threshold"])]
    if rep["near_misses"]:
        for it in rep["near_misses"]:
            c = row_cells(0, it)
            lines.append("- %s %s, %s, %s, %s%s" % (c[3], c[1], c[2], c[5], c[6], ("; " + c[8]) if c[8] else ""))
    else:
        lines.append("- none")
    lines += ["", "Legend: Fit = total (Sk skill, C comp, M mode, Sc scope, T tier), weights "
              "%d/%d/%d/%d/%d. Comp is annualized; ~ means parsed from JD text, - means none posted. "
              "Mode ? = the feed didn't say. Remote (limited) = the JD restricts where you can live, "
              "scored as onsite. Posted = first published date." % (
                  w.get("skill", 0), w.get("comp", 0), w.get("mode", 0), w.get("scope", 0), w.get("tier", 0))]
    return "\n".join(lines)


def still_live(vault, keys):
    live, unseen = [], []
    for r in read_table(Path(vault) / "applications" / "pipeline.md", ["Company", "Role", "Status"]):
        token = re.split(r"[|\s]", (r.get("Status") or "").strip() + " ")[0]
        if token not in OPEN_STATUSES:
            continue
        title, url = role_link(r["Role"])
        line = "- %s, %s (%s)" % (r["Company"], r["Role"], token)
        (live if url and ats.job_key(url) in keys else unseen).append(line)
    out = ["STILL LIVE (open pipeline rows seen in today's feeds): %d" % len(live)] + live
    out += ["", "Not seen in today's feeds (closed, or the board isn't in the registry; check with "
                "`boulder verify <url>`): %d" % len(unseen)] + unseen
    return "\n".join(out)


def append_pipeline(vault, items, today):
    path = Path(vault) / "applications" / "pipeline.md"
    urls = {role_link(r["Role"])[1] for r in read_table(path, ["Role"])} - {""}
    present = {ats.job_key(u) for u in urls} | urls
    rows, skipped = [], 0
    for it in items:
        p, r = it["posting"], it["score"]
        if p["url"] in present or ats.job_key(p["url"]) in present:
            skipped += 1
            continue
        present.add(ats.job_key(p["url"]))
        cells = row_cells(0, it)
        notes = "; ".join(x for x in [p["location"]] + it["flags"] + r["flags"] if x)
        row = [p["company"], cells[2], "Sweep (%s)" % p["ats"], cells[3], cells[4], cells[5], notes,
               "Sourced", "Review JD", today]
        if not re.match(r"^\[.+\]\(https?://\S+\)$", row[1]):
            print("skipping malformed row for %s: no job URL" % p["company"], file=sys.stderr)
            continue
        rows.append(row)
    if rows:
        append_rows(path, PIPELINE_HEADER, rows, "Pipeline")
    return len(rows), skipped


def add_parser(sub):
    p = sub.add_parser("sweep", help="pull every board in your registry, filter, score, and report",
                       description="Fetch every board in sweeps/registry.md (plus pack seeds), filter by "
                                   "your config, score what's left, and print a chat-ready table.")
    p.add_argument("--write", action="store_true", help="save the report to sweeps/logs/YYYY-MM-DD-sweep.md")
    p.add_argument("--append", action="store_true", help="append passing rows to applications/pipeline.md as Sourced")
    p.add_argument("--full", action="store_true", help="also list open pipeline rows that are still live")
    p.add_argument("--json", action="store_true", help="print machine-readable results instead of markdown")
    p.add_argument("--company", metavar="NAME", help="sweep only this company's board")
    p.add_argument("--body", type=int, default=0, metavar="N",
                   help="fetch JD bodies for the top N to catch residency limits and comp in prose")
    p.add_argument("--no-seeds", action="store_true", help="ignore the pack's seed_boards")
    p.set_defaults(func=run)
