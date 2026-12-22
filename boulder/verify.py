"""`verify`: is this posting still live? Asks the ATS feed, never the HTML page (an SPA shell or a
"job not found" page can both return 200). Unknown is never reported as closed."""
import re
from urllib.parse import parse_qs, unquote, urlparse

from boulder import ats

LOCALE = re.compile(r"^[a-z]{2}(-[A-Za-z]{2,3})?$")


def _route(url):
    """URL -> (ats, slug, job_id) or (None, None, None). Workday job_id is the externalPath."""
    u = urlparse(url.strip())
    host = (u.hostname or "").lower()
    parts = [unquote(x) for x in u.path.split("/") if x]
    if host.endswith("greenhouse.io"):
        eu = ats.GH_EU if host.endswith(".eu.greenhouse.io") else ""
        q = parse_qs(u.query)
        if q.get("for") and q.get("token"):
            return "greenhouse", eu + q["for"][0], q["token"][0]
        m = re.search(r"/([^/]+)/jobs/(\d+)", u.path)
        if m:
            return "greenhouse", eu + unquote(m.group(1)), m.group(2)
    if host == "jobs.ashbyhq.com" and len(parts) >= 2:
        return "ashby", parts[0], parts[1]
    if host == "jobs.lever.co" and len(parts) >= 2:
        return "lever", parts[0], parts[1]
    if host in ("jobs.smartrecruiters.com", "careers.smartrecruiters.com") and len(parts) >= 2:
        m = re.match(r"\d+", parts[1])
        if m:
            return "smartrecruiters", parts[0], m.group(0)
    m = re.match(r"^([^.]+)\.wd(\d+)\.myworkdayjobs\.com$", host)
    if m:
        segs = parts[1:] if parts and LOCALE.match(parts[0]) else parts
        if len(segs) >= 2 and "job" in segs:
            site = segs[0]
            return "workday", "%s/wd%s/%s" % (m.group(1), m.group(2), site), "/" + "/".join(segs[1:])
    return None, None, None


def fetch_jd(url):
    """dict(live, ats, title, location, comp, posted, body, url, note). live is True, False
    (the ATS positively lacks the job) or None (unknown ATS, network error, ambiguous answer)."""
    out = {"live": None, "ats": "", "title": "", "location": "", "comp": "", "posted": "", "body": "",
           "url": url, "note": ""}
    name, slug, job = _route(url)
    if not name:
        out["note"] = "not a Greenhouse, Lever, Ashby, Workday or SmartRecruiters job URL"
        return out
    out["ats"] = name
    try:
        p = None
        if name == "greenhouse":
            st, d = ats.fetch_json(ats.gh_api(slug, job))
            if st == 404 and slug.startswith(ats.GH_EU):
                # EU routing is newer and less certain: only the board list can prove it's gone
                lst, ld = ats.fetch_json(ats.gh_api(slug))
                if lst == 200 and ld is not None:
                    if job not in {str(j.get("id")) for j in ld.get("jobs") or []}:
                        out["live"], out["note"] = False, "not in the Greenhouse EU board list"
                        return out
                else:
                    out["note"] = "Greenhouse EU answered 404 and the board list HTTP %s; can't tell" % lst
                    return out
            elif st == 404:
                out["live"], out["note"] = False, "Greenhouse returns 404 for this job"
                return out
            if st == 200 and d:
                p = ats.gh_job(d, slug, slug)
        elif name in ("ashby", "lever"):
            st, d = ats.fetch_json((ats.ASHBY if name == "ashby" else ats.LEVER) % ats.q(slug))
            if st == 200 and d is not None:
                feed = ats.parse_ashby(d, slug, slug, listed_only=False) if name == "ashby" \
                    else ats.parse_lever(d if isinstance(d, list) else [], slug, slug)
                p = next((x for x in feed if x["id"].lower() == job.lower()), None)
                if p is None:
                    out["live"], out["note"] = False, "not in the %s feed (%d live postings)" % (name, len(feed))
                    return out
        elif name == "smartrecruiters":
            st, d = ats.fetch_json(ats.SR_ONE % (ats.q(slug), ats.q(job)))
            if st == 200 and d:
                p = ats.parse_smartrecruiters({"content": [d]}, slug, slug)[0]
                sections = ((d.get("jobAd") or {}).get("sections") or {}).values()
                ats.with_body(p, "\n".join(ats.strip_html(x.get("text")) for x in sections if isinstance(x, dict)))
        elif name == "workday":
            tenant, n, site = ats.split_workday(slug)
            path = "/".join(ats.q(x) for x in job.split("/"))
            st, d = ats.fetch_json((ats.WD_HOST % (tenant, n)) + "/wday/cxs/%s/%s%s" % (tenant, site, path))
            info = (d or {}).get("jobPostingInfo") if st == 200 else None
            if info:
                p = ats.posting(company=tenant, ats="workday", slug=slug, title=info.get("title") or "",
                                location=info.get("location") or "", url=url,
                                remote=ats.remote_from_text(info.get("location") or ""),
                                posted=ats._iso(info.get("startDate")) or ats.workday_posted(info.get("postedOn")))
                ats.with_body(p, ats.strip_html(info.get("jobDescription")))
        if p is None:
            out["note"] = "%s answered HTTP %s; can't tell" % (name, st)
            return out
    except ats.FetchError as e:
        out["note"] = str(e)
        return out
    out.update(live=True, title=p["title"], location=p["location"], comp=ats.comp_str(p),
               posted=p["posted"], body=p["body"])
    return out


def run(args):
    closed = unknown = False
    for url in args.urls:
        r = fetch_jd(url)
        if r["live"] is True:
            bits = [r["title"], r["location"], r["comp"], "posted " + r["posted"] if r["posted"] else ""]
            print("LIVE     %-15s %s | %s" % (r["ats"], " | ".join(b for b in bits if b), url))
        elif r["live"] is False:
            closed = True
            print("CLOSED   %-15s %s (%s)" % (r["ats"], url, r["note"]))
        else:
            unknown = True
            print("UNKNOWN  %-15s %s (%s)" % (r["ats"] or "-", url, r["note"]))
    return 1 if closed else 3 if unknown else 0


def add_parser(sub):
    p = sub.add_parser("verify", help="check whether job postings are still live",
                       description="Ask each posting's ATS feed whether the job is still open. "
                                   "Exit 0 all live, 1 any closed, 3 any unknown.")
    p.add_argument("urls", nargs="+", metavar="URL", help="job posting URL(s)")
    p.set_defaults(func=run)
