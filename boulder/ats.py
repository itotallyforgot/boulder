"""Board fetchers for public ATS feeds. Every posting comes back as the same flat dict.

Posting keys: company, ats, slug, id, title, location, remote (True/False/None), url,
posted (ISO date or ""), comp_min, comp_max, comp_currency, comp_source
("structured", "prose" or ""), body (plain text, "" unless the feed or a detail
fetch supplied it). Comp values are annualized (hourly x 2080, monthly x 12).
"""
import html
import http.client
import json
import re
import socket
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

from boulder import __version__

UA = "boulder/%s (+https://github.com/itotallyforgot/boulder)" % __version__
TIMEOUT = 20
ATS_NAMES = ("greenhouse", "lever", "ashby", "workday", "smartrecruiters")

GH_EU = "eu:"        # registry slug prefix for boards hosted on job-boards.eu.greenhouse.io
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/%s?includeCompensation=true"
LEVER = "https://api.lever.co/v0/postings/%s?mode=json"
SR_LIST = "https://api.smartrecruiters.com/v1/companies/%s/postings?limit=100&offset=%d"
SR_ONE = "https://api.smartrecruiters.com/v1/companies/%s/postings/%s"
WD_HOST = "https://%s.wd%s.myworkdayjobs.com"
WD_MAX_TERMS = 6     # one search request per term, single words work best
WD_MAX_PAGES = 5     # 20 postings per page, so at most 100 per term
SR_MAX_PAGES = 10


class FetchError(Exception):
    """Network failure or a non-200 answer. Never means "no jobs"."""

    def __init__(self, msg, status=None):
        Exception.__init__(self, msg)
        self.status = status


def fetch_json(url, payload=None, tries=3):
    """GET, or POST JSON when payload is given. Returns (status, data).

    4xx comes back as (code, None) so callers can tell "wrong slug" from "network down".
    5xx, timeouts and connection errors retry with backoff, then raise FetchError.
    """
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    for i in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                raw = r.read().decode("utf-8", "replace")
                status = r.status
        except urllib.error.HTTPError as e:
            if (e.code >= 500 or e.code == 429) and i < tries:     # 429: parallel fetches on one host
                time.sleep(3.0 * i if e.code == 429 else 1.5 * i)
                continue
            if e.code >= 500:
                raise FetchError("HTTP %d after %d tries" % (e.code, i), e.code)
            return e.code, None
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
            if i < tries:
                time.sleep(1.5 * i)
                continue
            raise FetchError("%s after %d tries: %s" % (type(e).__name__, i, getattr(e, "reason", e)))
        except (ValueError, http.client.HTTPException, UnicodeError) as e:
            # bad URL (spaces, unicode, unknown scheme) or a garbled response: this board failed
            raise FetchError("%s: %s" % (type(e).__name__, e))
        try:
            return status, json.loads(raw)
        except ValueError:
            raise FetchError("response wasn't JSON", status)


# ---------------------------------------------------------------- comp parsing

_CUR = r"((?:US|CA|C|AU|A)?\$|£|€)"
_NUM = r"(\d[\d,]*(?:\.\d+)?)\s?([kK](?![a-zA-Z]))?(?!\s*(?:m\b|mm\b|million|b\b|bn\b|billion))"
MONEY = re.compile(_CUR + r"\s?" + _NUM +
                   r"(?:\s*(?:-|–|—|to)\s*" + _CUR + r"?\s?" + _NUM + r")?", re.I)
HOURLY = re.compile(r"per hour|/\s?h(?:ou)?r\b|an hour|hourly", re.I)
MONTHLY = re.compile(r"per month|/\s?mo(?:nth)?\b|monthly", re.I)
CURRENCY = {"$": "USD", "us$": "USD", "ca$": "CAD", "c$": "CAD", "au$": "AUD", "a$": "AUD",
            "£": "GBP", "€": "EUR"}


def _num(digits, k):
    try:
        v = float(digits.replace(",", ""))
    except ValueError:
        return 0.0
    return v * 1000 if k else v


def annualize(value, interval):
    """Hourly x 2080, weekly x 52, monthly x 12, anything else as-is."""
    i = (interval or "").lower()
    if "hour" in i:
        return value * 2080
    if "week" in i:
        return value * 52
    if "month" in i:
        return value * 12
    return value


def parse_comp(text):
    """Find pay in free text. Returns (min, max, currency) annualized, or (0, 0, "").

    Ranges beat single figures (a lone "$10,000 signing bonus" shouldn't set the floor).
    Figures under 1000 count only with an hourly or monthly marker next to them.
    """
    ranges, singles, cur = [], [], ""
    for m in MONEY.finditer(text or ""):
        near = text[max(0, m.start() - 25):m.end() + 30]
        unit = "hour" if HOURLY.search(near) else "month" if MONTHLY.search(near) else ""
        lo = _num(m.group(2), m.group(3))
        hi = _num(m.group(5), m.group(6)) if m.group(5) else 0.0
        if m.group(6) and not m.group(3) and lo < 1000:
            lo *= 1000          # "$180 - $220K"
        vals = []
        for v in (lo, hi):
            if not v:
                continue
            if v < 1000 and not unit:
                continue
            v = annualize(v, unit)
            if 20000 <= v <= 5000000:
                vals.append(v)
        if not vals:
            continue
        cur = cur or CURRENCY.get(m.group(1).lower(), "USD")
        (ranges if len(vals) == 2 else singles).append(vals)
    pool = ranges or singles
    if not pool:
        return 0, 0, ""
    return int(min(min(v) for v in pool)), int(max(max(v) for v in pool)), cur


def comp_str(p):
    """Human comp string: "$180K-$220K", "~" prefix when it came from JD prose."""
    if not p.get("comp_max"):
        return ""
    cur = p.get("comp_currency") or "USD"
    sym, pre = ("$", "") if cur == "USD" else ("", cur + " ")

    def k(v):
        return "%s%dK" % (sym, round(v / 1000.0))
    lo, hi = p.get("comp_min") or p["comp_max"], p["comp_max"]
    s = k(hi) if lo == hi else "%s-%s" % (k(lo), k(hi))
    return ("~" if p.get("comp_source") == "prose" else "") + pre + s


# ---------------------------------------------------------------- helpers

def q(part):
    """One URL path segment, percent-encoded (slugs come from hand-edited markdown)."""
    return quote(str(part), safe="")


def gh_split(slug):
    """Registry slug -> (host prefix, bare slug): 'eu:acme' -> ('eu.', 'acme')."""
    return ("eu.", slug[len(GH_EU):]) if slug.startswith(GH_EU) else ("", slug)


def gh_api(slug, job=None):
    """Greenhouse API URL for a board, or one job on it. `eu:slug` routes to the EU host."""
    eu, bare = gh_split(slug)
    url = "https://boards-api.%sgreenhouse.io/v1/boards/%s/jobs" % (eu, q(bare))
    return url if job is None else url + "/%s?content=true&pay_transparency=true" % q(job)


def strip_html(s):
    """HTML (possibly HTML-escaped HTML, as Greenhouse sends it) to plain text."""
    s = html.unescape(s or "")
    s = re.sub(r"(?i)<\s*(br|/p|/li|/h\d|/div)\s*/?>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    lines = (re.sub(r"[ \t\xa0]+", " ", ln).strip() for ln in s.splitlines())
    return "\n".join(ln for ln in lines if ln)


def remote_from_text(text):
    t = (text or "").strip().lower()
    if not t or re.match(r"^\d+ locations?$", t):
        return None
    if re.search(r"\bremote\b|work from home|\banywhere\b", t) and not re.search(r"\bhybrid\b", t):
        return True
    return False


def _mode(workplace, location):
    w = (workplace or "").lower().replace("-", "").replace("_", "")
    if w == "remote":
        return True
    if w in ("hybrid", "onsite", "inoffice"):
        return False
    return remote_from_text(location)


def _iso(s):
    return (s or "")[:10] if re.match(r"\d{4}-\d{2}-\d{2}", s or "") else ""


def posting(**kw):
    p = dict(company="", ats="", slug="", id="", title="", location="", remote=None, url="",
             posted="", comp_min=0, comp_max=0, comp_currency="", comp_source="", body="")
    p.update(kw)
    return p


def set_comp(p, lo, hi, cur, source):
    if hi or lo:
        p.update(comp_min=int(lo or hi), comp_max=int(hi or lo), comp_currency=cur or "USD",
                 comp_source=source)
    return p


def with_body(p, body):
    """Attach plain-text body; fill comp from prose if no structured comp."""
    p["body"] = body or ""
    if not p["comp_source"] and p["body"]:
        set_comp(p, *parse_comp(p["body"]), source="prose")
    return p


def job_key(url):
    """Stable id for a job URL, so the same posting matches across link styles."""
    u = (url or "").strip()
    m = re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", u, re.I)
    if m:
        return m.group(0).lower()
    m = (re.search(r"[?&](?:gh_jid|token)=(\d+)", u) or re.search(r"/jobs?/(\d{4,})", u)
         or re.search(r"smartrecruiters\.com/[^/]+/(\d+)", u))
    if m:
        return m.group(1)
    m = re.search(r"myworkdayjobs\.com/.*/([^/?#]+)", u)
    if m:
        return m.group(1).lower()
    return re.sub(r"[?#].*$", "", u).rstrip("/").lower()


# ---------------------------------------------------------------- parsers

def gh_job(j, slug, company):
    loc = (j.get("location") or {}).get("name") or ""
    p = posting(company=company, ats="greenhouse", slug=slug, id=str(j.get("id", "")),
                title=(j.get("title") or "").strip(), location=loc, remote=remote_from_text(loc),
                url="https://job-boards.%sgreenhouse.io/%s/jobs/%s" % (gh_split(slug) + (j.get("id", ""),)),
                posted=_iso(j.get("first_published")))   # never updated_at: boards restamp it
    ranges = j.get("pay_input_ranges") or []
    if ranges:
        lo = min(r.get("min_cents") or 0 for r in ranges) / 100.0
        hi = max(r.get("max_cents") or 0 for r in ranges) / 100.0
        if hi and hi < 1000:     # no unit field; a three-digit "salary" is an hourly rate
            lo, hi = lo * 2080, hi * 2080
        set_comp(p, lo, hi, ranges[0].get("currency_type") or "USD", "structured")
    if j.get("content"):
        with_body(p, strip_html(j["content"]))
    return p


def parse_greenhouse(data, slug, company):
    return [gh_job(j, slug, company) for j in (data or {}).get("jobs") or []]


def parse_ashby(data, slug, company, listed_only=True):
    out = []
    for j in (data or {}).get("jobs") or []:
        if listed_only and j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""]
        for s in j.get("secondaryLocations") or []:
            locs.append(s.get("location", "") if isinstance(s, dict) else str(s))
        loc = "; ".join(x for x in locs if x)
        wt = j.get("workplaceType") or ""          # trust this, not isRemote
        if wt.lower() == "hybrid" and "hybrid" not in loc.lower():
            loc += " (Hybrid)"
        p = posting(company=company, ats="ashby", slug=slug, id=str(j.get("id", "")),
                    title=(j.get("title") or "").strip(), location=loc, remote=_mode(wt, loc),
                    url=j.get("jobUrl") or j.get("applyUrl") or "", posted=_iso(j.get("publishedAt")))
        comp = j.get("compensation") or {}
        summary = comp.get("compensationTierSummary") or comp.get("scrapeableCompensationSalarySummary")
        if summary:
            set_comp(p, *parse_comp(summary), source="structured")
        with_body(p, j.get("descriptionPlain") or strip_html(j.get("descriptionHtml")))
        out.append(p)
    return out


def parse_lever(data, slug, company):
    out = []
    for j in data or []:
        cats = j.get("categories") or {}
        loc = cats.get("location") or "; ".join(cats.get("allLocations") or [])
        wt = j.get("workplaceType") or ""
        if wt.lower() == "hybrid" and "hybrid" not in loc.lower():
            loc += " (Hybrid)"
        created = j.get("createdAt")
        p = posting(company=company, ats="lever", slug=slug, id=str(j.get("id", "")),
                    title=(j.get("text") or "").strip(), location=loc, remote=_mode(wt, loc),
                    url=j.get("hostedUrl") or "",
                    posted=datetime.fromtimestamp(created / 1000.0, tz=timezone.utc).date().isoformat()
                    if isinstance(created, (int, float)) else "")
        sal = j.get("salaryRange") or {}
        if sal.get("max") or sal.get("min"):
            iv = sal.get("interval") or ""
            set_comp(p, annualize(sal.get("min") or 0, iv), annualize(sal.get("max") or 0, iv),
                     sal.get("currency") or "USD", "structured")
        parts = [j.get("descriptionPlain") or ""]
        for lst in j.get("lists") or []:
            parts.append("%s\n%s" % (lst.get("text", ""), strip_html(lst.get("content"))))
        parts.append(j.get("additionalPlain") or "")
        with_body(p, "\n".join(x for x in parts if x.strip()))
        out.append(p)
    return out


def parse_smartrecruiters(data, slug, company):
    out = []
    for j in (data or {}).get("content") or []:
        lo = j.get("location") or {}
        loc = lo.get("fullLocation") or ", ".join(
            x for x in (lo.get("city"), lo.get("region"), (lo.get("country") or "").upper()) if x)
        remote = bool(lo["remote"]) if "remote" in lo else remote_from_text(loc)
        if remote and "remote" not in loc.lower():
            loc = (loc + " (Remote)").strip()
        out.append(posting(company=company, ats="smartrecruiters", slug=slug, id=str(j.get("id", "")),
                           title=(j.get("name") or "").strip(), location=loc, remote=remote,
                           url="https://jobs.smartrecruiters.com/%s/%s" % (slug, j.get("id", "")),
                           posted=_iso(j.get("releasedDate"))))
    return out


def workday_posted(text, today=None):
    """Workday says "Posted 3 Days Ago". "30+ Days Ago" has no real date, so it's ""."""
    today = today or date.today()
    t = (text or "").lower()
    if "today" in t:
        return today.isoformat()
    if "yesterday" in t:
        return (today - timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)(\+?)\s*days? ago", t)
    if m and not m.group(2):
        return (today - timedelta(days=int(m.group(1)))).isoformat()
    return _iso(text)


def split_workday(slug):
    """Registry slug "tenant/wd5/site" -> (tenant, "5", site)."""
    parts = [x for x in (slug or "").split("/") if x]
    name = re.compile(r"^[A-Za-z0-9_-]+$")
    if len(parts) != 3 or not re.match(r"^wd\d+$", parts[1], re.I) \
            or not name.match(parts[0]) or not name.match(parts[2]):
        raise FetchError("Workday slug must look like tenant/wd5/site (letters, digits, _ and - only), "
                         "got %r" % slug)
    return parts[0], parts[1][2:], parts[2]


def parse_workday(data, slug, company, today=None):
    tenant, n, site = split_workday(slug)
    base = WD_HOST % (tenant, n)
    out = []
    for j in (data or {}).get("jobPostings") or []:
        path = j.get("externalPath") or ""
        loc = j.get("locationsText") or ""
        out.append(posting(company=company, ats="workday", slug=slug, id=path.rsplit("/", 1)[-1],
                           title=(j.get("title") or "").strip(), location=loc,
                           remote=remote_from_text(loc + " " + (j.get("remoteType") or "")),
                           url="%s/%s%s" % (base, site, path), posted=workday_posted(j.get("postedOn"), today)))
    return out


# ---------------------------------------------------------------- fetchers

def _check(status, data, ats_name, slug):
    if status == 200 and data is not None:
        return
    hint = ""
    if status == 404:
        hint = ": wrong site name" if ats_name == "workday" else ": board not found, check the slug"
    elif status == 422 and ats_name == "workday":
        hint = ": wrong tenant or wdN"
    elif status in (403, 429):
        hint = ": blocked or rate limited"
    raise FetchError("%s %s: HTTP %s%s" % (ats_name, slug, status, hint), status)


def fetch_board(board, terms=(), warnings=None):
    """All postings on one board. Raises FetchError on any failure (never returns [] for an error).

    board: {"company", "ats", "slug"}. terms: Workday search words (Workday has no list-all feed
    worth paging through, so it's searched one word at a time). `warnings`, if a list, collects
    board-level notes such as a Workday term that hit the 100-posting cap.
    """
    name, slug = (board.get("ats") or "").lower(), board.get("slug") or ""
    company = board.get("company") or slug
    if name == "greenhouse":
        st, d = fetch_json(gh_api(slug))
        _check(st, d, name, slug)
        return parse_greenhouse(d, slug, company)
    if name == "ashby":
        st, d = fetch_json(ASHBY % q(slug))
        _check(st, d, name, slug)
        return parse_ashby(d, slug, company)
    if name == "lever":
        st, d = fetch_json(LEVER % q(slug))
        _check(st, d, name, slug)
        if not isinstance(d, list):
            raise FetchError("lever %s: unexpected response shape" % slug)
        return parse_lever(d, slug, company)
    if name == "smartrecruiters":
        out = []
        for page in range(SR_MAX_PAGES):
            st, d = fetch_json(SR_LIST % (q(slug), page * 100))
            _check(st, d, name, slug)
            batch = parse_smartrecruiters(d, slug, company)
            out += batch
            if len(batch) < 100 or len(out) >= (d.get("totalFound") or 0):
                break
        return out
    if name == "workday":
        tenant, n, site = split_workday(slug)
        api = (WD_HOST % (tenant, n)) + "/wday/cxs/%s/%s/jobs" % (tenant, site)
        seen = {}
        for term in list(terms or [""])[:WD_MAX_TERMS]:
            total = got = 0
            for page in range(WD_MAX_PAGES):
                st, d = fetch_json(api, {"searchText": term, "limit": 20, "offset": page * 20,
                                         "appliedFacets": {}})
                _check(st, d, name, slug)
                total = d.get("total") or total     # Workday sends total on the first page only
                batch = parse_workday(d, slug, company)
                got += len(batch)
                for p in batch:
                    seen.setdefault(p["url"], p)
                if len(batch) < 20 or (page + 1) * 20 >= total:
                    break
            if warnings is not None and total > got:
                warnings.append("Workday %s: showing %d of %d for '%s'" % (tenant, got, total, term))
        return list(seen.values())
    raise FetchError("unknown ATS %r (use one of: %s)" % (board.get("ats"), ", ".join(ATS_NAMES)))


def fetch_body(p):
    """Fill p["body"] (and prose comp) from the job's detail endpoint. Returns p."""
    if p.get("body"):
        return p
    name, slug = p["ats"], p["slug"]
    if name == "greenhouse":
        st, d = fetch_json(gh_api(slug, p["id"]))
        _check(st, d, name, slug)
        full = gh_job(d, slug, p["company"])
        if not p["comp_source"] and full["comp_source"]:
            set_comp(p, full["comp_min"], full["comp_max"], full["comp_currency"], full["comp_source"])
        return with_body(p, full["body"])
    if name == "smartrecruiters":
        st, d = fetch_json(SR_ONE % (q(slug), q(p["id"])))
        _check(st, d, name, slug)
        sections = ((d.get("jobAd") or {}).get("sections") or {}).values()
        return with_body(p, "\n".join(strip_html(s.get("text")) for s in sections if isinstance(s, dict)))
    if name == "workday":
        tenant, n, site = split_workday(slug)
        path = p["url"].split("/" + site, 1)[-1]
        st, d = fetch_json((WD_HOST % (tenant, n)) + "/wday/cxs/%s/%s%s" % (tenant, site, path))
        _check(st, d, name, slug)
        return with_body(p, strip_html((d.get("jobPostingInfo") or {}).get("jobDescription")))
    return p
