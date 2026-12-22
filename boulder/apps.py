"""`new-app`: scaffold applications/<slug>/ for one application."""
import datetime
import re
import sys
from pathlib import Path

from boulder import config

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

JD_TODO = """---
url: {url}
title: ""
location: ""
comp: ""
posted: ""
captured: {today}
---
# Job description

TODO: paste the full posting text here, word for word. Postings disappear, so
capture it now. Don't summarize and don't fill gaps from memory.

Source: {url}
"""


def jd_markdown(url, jd, today):
    head = ["---"]
    for key in ("url", "title", "location", "comp", "posted"):
        val = str(jd.get(key) or (url if key == "url" else "")).replace('"', "'")
        head.append('%s: "%s"' % (key, val))
    head += ["captured: %s" % today, "---", "# %s" % (jd.get("title") or "Job description"), ""]
    return "\n".join(head) + (jd.get("body") or "").strip() + "\n"


def fetch(url):
    """JD dict from verify.fetch_jd, or None with a printed warning. Never invents text."""
    try:
        from boulder.verify import fetch_jd
        jd = fetch_jd(url)
    except ImportError:
        print("WARN verify module not available; wrote a JD template to fill by hand")
        return None
    except Exception as e:  # network, parse, anything: fall back to the template
        print("WARN couldn't fetch the posting (%s); wrote a JD template to fill by hand" % e)
        return None
    jd = jd or {}
    if jd.get("live") is False:
        print("WARN the ATS says this posting is gone (%s); wrote a JD template" % (jd.get("note") or "closed"))
        return None
    if not jd.get("live") or not (jd.get("body") or "").strip():
        print("WARN couldn't confirm the posting is live (%s); that's unknown, not closed. "
              "Wrote a JD template to fill by hand" % (jd.get("note") or "no posting text returned"))
        return None
    return jd


def fit_vet(cfg, company, role, jd):
    s = cfg["search"]
    floor = s.get("comp_floor_base") or 0
    floor_txt = "%s %s base" % ("{:,}".format(floor), s.get("comp_currency", "USD")) if floor else "not set"
    excluded = [c.lower() for c in s.get("exclude_companies") or []]
    if company:
        excl = "FAIL" if company.lower() in excluded else "pass"
    else:
        excl = "?"
    where = s.get("remote", "any")
    if s.get("locations_ok"):
        where += "; ok: " + ", ".join(s["locations_ok"])
    posted_comp = (jd or {}).get("comp") or "not posted"
    posted_loc = (jd or {}).get("location") or "?"
    return """# Fit vet: {company} / {role}

Fill this in before you apply. Gates are pass/fail; any FAIL means don't apply
unless you write down why you're making an exception.

## Gates

| Gate | Your rule | This posting | Result |
| --- | --- | --- | --- |
| Comp floor | {floor} | {pcomp} | ? |
| Location / remote | {where} | {ploc} | ? |
| Excluded company | {nexcl} on your exclude list | {company} | {excl} |
| Work authorization | check by hand | ? | ? |

## Score (1, 3, or 5 each)

| Dimension | Score | Why |
| --- | --- | --- |
| Skill fit |  |  |
| Level fit |  |  |
| Comp |  |  |
| Mode/location |  |  |
| Company interest |  |  |
| **Total** | **/25** |  |

Tiers: A is 20+, B is 15+, C is 11+. Below 11, pass.

## Verdict

Apply / Pass / Watch:

Reason:
""".format(company=company or "?", role=role or "?", floor=floor_txt, pcomp=posted_comp,
           where=where, ploc=posted_loc, nexcl=len(excluded), excl=excl)


CORRESPONDENCE = """# Correspondence log

Every message in or out, newest at the bottom. Link drafts and attachments.

| Date | Direction | Who | Channel | Summary / artifact |
| --- | --- | --- | --- | --- |
"""

PREP = """# Prep notes

- Round prep template: [TEMPLATE-round-prep](../../interview-prep/TEMPLATE-round-prep.md)
- Debrief template: [TEMPLATE-debrief](../../interview-prep/TEMPLATE-debrief.md)
- Stories: [star-bank](../../stories/star-bank.md)

For each round, copy the prep template into this folder as `round-N-prep.md`,
and write `round-N-debrief.md` within a day of the call.

## Why this company

## Why this role

## Questions to ask
"""


def run(args):
    slug = args.slug
    if not SLUG.match(slug):
        print("slug must be kebab-case (lowercase letters, digits, single hyphens), e.g. acme-corp-senior-accountant",
              file=sys.stderr)
        return 2
    vault = config.vault_from_args(args)
    cfg = config.load(vault)
    folder = Path(vault) / "applications" / slug
    folder.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()

    jd = fetch(args.url) if args.url else None
    company = args.company or ""
    role = args.role or (jd or {}).get("title") or ""
    files = {
        "jd.md": jd_markdown(args.url, jd, today) if jd else JD_TODO.format(url=args.url or "", today=today),
        "fit-vet.md": fit_vet(cfg, company, role, jd),
        "correspondence-log.md": CORRESPONDENCE,
        "prep-notes.md": PREP,
    }
    for name, text in files.items():
        path = folder / name
        if path.exists():
            print("kept   %s (already exists)" % path.relative_to(vault))
        else:
            path.write_text(text, encoding="utf-8")
            print("wrote  %s" % path.relative_to(vault))

    print("\nNext:")
    track = 'boulder track --new "%s" --role "%s"' % (company or "COMPANY", role or "ROLE")
    if args.url:
        track += ' --url "%s"' % args.url
    print("  " + track)
    print("  cp resume/variants/_TEMPLATE.md resume/variants/%s.md   # then tailor it" % slug)
    print("  boulder render %s" % slug)
    return 0


def add_parser(sub):
    p = sub.add_parser("new-app", help="create an application folder (JD, fit vet, log, prep)")
    p.add_argument("slug", help="kebab-case folder name, e.g. acme-corp-senior-accountant")
    p.add_argument("--url", help="posting URL; the JD is captured if the posting is live")
    p.add_argument("--company")
    p.add_argument("--role")
    p.set_defaults(func=run)
