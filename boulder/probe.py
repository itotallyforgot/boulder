"""`probe`: find a company's ATS board and print a registry row for it."""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import parse_qs, urlparse

from boulder import ats, config
from boulder.sweep import append_rows, read_table

REGISTRY_HEADER = ["Company", "ATS", "Slug", "Tier", "Notes"]
GUESSABLE = ("greenhouse", "lever", "ashby", "smartrecruiters")
LOCALE = re.compile(r"^[a-z]{2}(-[A-Za-z]{2,3})?$")
SUFFIXES = re.compile(r"\b(inc|llc|ltd|limited|corp|corporation|co|company|the|plc|gmbh)\b")
WORKDAY_HINT = ("Workday boards can't be guessed from a name. Open the company's careers page, copy "
                "the URL (it looks like https://<tenant>.wd5.myworkdayjobs.com/<site>) and run "
                "`boulder probe <that URL>`.")


def detect_from_url(url):
    """Careers or job URL -> (ats, slug), or (None, None). Workday slug is tenant/wdN/site."""
    u = urlparse(url.strip() if "://" in url else "https://" + url.strip())
    host = (u.hostname or "").lower()
    parts = [x for x in u.path.split("/") if x]
    eu = ats.GH_EU if host.endswith(".eu.greenhouse.io") else ""
    if host in ("boards.greenhouse.io", "job-boards.greenhouse.io",
                "boards.eu.greenhouse.io", "job-boards.eu.greenhouse.io"):
        q = parse_qs(u.query)
        if q.get("for"):
            return "greenhouse", eu + q["for"][0]
        if parts and parts[0] != "embed":
            return "greenhouse", eu + parts[0]
    if host in ("boards-api.greenhouse.io", "boards-api.eu.greenhouse.io") and len(parts) >= 3 \
            and parts[1] == "boards":
        return "greenhouse", eu + parts[2]
    if host == "jobs.lever.co" and parts:
        return "lever", parts[0]
    if host == "jobs.ashbyhq.com" and parts:
        return "ashby", parts[0]
    if host in ("jobs.smartrecruiters.com", "careers.smartrecruiters.com") and parts:
        return "smartrecruiters", parts[0]
    m = re.match(r"^([^.]+)\.wd(\d+)\.myworkdayjobs\.com$", host)
    if m:
        segs = parts[1:] if parts and LOCALE.match(parts[0]) else parts
        if segs:
            return "workday", "%s/wd%s/%s" % (m.group(1), m.group(2), segs[0])
    return None, None


def slug_candidates(name):
    """Likely slugs for a company name, most likely first: joined, hyphenated, first word."""
    n = SUFFIXES.sub(" ", name.lower().replace("&", " and "))
    words = re.findall(r"[a-z0-9]+", n)
    if not words:
        return []
    out = []
    for c in ("".join(words), "-".join(words), words[0]):
        if c not in out:
            out.append(c)
    return out


def check(ats_name, slug, company):
    """("confirmed"|"empty"|"missing"|"error", job count, detail)."""
    try:
        jobs = ats.fetch_board({"ats": ats_name, "slug": slug, "company": company}, terms=[""])
    except ats.FetchError as e:
        return ("missing" if e.status in (404, 422) else "error"), 0, str(e)
    return ("confirmed" if jobs else "empty"), len(jobs), ""


def probe_one(arg):
    """Returns (company label, [(ats, slug, status, count, detail)], workday_hint)."""
    if "://" in arg or re.search(r"\.(io|co|com)/", arg):
        name, slug = detect_from_url(arg)
        if not name:
            return arg, [], True
        label = slug.split("/")[0]
        label = label[len(ats.GH_EU):] if label.startswith(ats.GH_EU) else label
        return label, [(name, slug) + check(name, slug, label)], False
    tries = [(a, s) for s in slug_candidates(arg) for a in GUESSABLE]
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(lambda t: t + check(t[0], t[1], arg), tries))
    # SmartRecruiters answers 200 with zero jobs for any slug, so an empty SR board proves nothing.
    res = [r for r in res if not (r[0] == "smartrecruiters" and r[2] == "empty")]
    return arg, res, not any(r[2] == "confirmed" for r in res)


def run(args):
    today = date.today().isoformat()
    rows, any_hint, all_found = [], False, True
    for arg in args.targets:
        label, res, hint = probe_one(arg)
        print(label)
        for name, slug, status, count, detail in res:
            if status == "confirmed":
                print("  confirmed    %-15s %s (%d jobs)" % (name, slug, count))
                rows.append([label, name, slug, "B", "probed %s, %d jobs" % (today, count)])
            elif status == "empty":
                print("  unconfirmed  %-15s %s (board exists, no jobs)" % (name, slug))
            elif status == "error":
                print("  couldn't check %s %s: %s" % (name, slug, detail))
        missing = sum(1 for r in res if r[2] == "missing")
        if missing:
            print("  not found on %d ATS/slug combination(s)" % missing)
        if not res:
            print("  not a recognized ATS URL")
        if not any(r[2] == "confirmed" for r in res):
            all_found = False
        any_hint = any_hint or hint
    if rows:
        print("\nRegistry rows (check the company behind each slug before trusting it):")
        print("| " + " | ".join(REGISTRY_HEADER) + " |")
        print("|---|---|---|---|---|")
        for r in rows:
            print("| " + " | ".join(r) + " |")
        if not args.append:
            print("add with --append to write them to sweeps/registry.md")
    if any_hint:
        print("\n" + WORKDAY_HINT)
    if args.append and rows:
        path = config.vault_from_args(args) / "sweeps" / "registry.md"
        have = {(r["ATS"].strip().lower(), r["Slug"].strip("` ").lower())
                for r in read_table(path, ["ATS", "Slug"])}
        new = [r for r in rows if (r[1], r[2].lower()) not in have]
        if new:
            append_rows(path, REGISTRY_HEADER, new, "Registry")
        print("\nregistry.md: added %d row(s), %d already there" % (len(new), len(rows) - len(new)))
    return 0 if all_found else 3


def add_parser(sub):
    p = sub.add_parser("probe", help="find a company's ATS board and print a registry row",
                       description="Guess a company's Greenhouse, Lever, Ashby or SmartRecruiters slug "
                                   "from its name, or read the ATS from a careers URL (Workday needs the URL).")
    p.add_argument("targets", nargs="+", metavar="COMPANY_OR_URL", help="company name(s) or careers URL(s)")
    p.add_argument("--append", action="store_true", help="add confirmed rows to sweeps/registry.md")
    p.set_defaults(func=run)
