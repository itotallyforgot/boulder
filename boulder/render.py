"""`render`: resume variant markdown -> one ATS-friendly HTML file -> PDF via a headless browser."""
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from boulder import claims, config, doctor, tracker

SECTIONS = ["Summary", "Experience", "Projects", "Skills", "Education"]
ROLE = re.compile(r"^\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*(.+?)\s*$")
YEAR = re.compile(r"\b(19|20)\d{2}\b")
HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def _check_dates(dates):
    parts = re.split(r"\s+-\s+", dates.strip())
    ok = 1 <= len(parts) <= 2 and YEAR.search(parts[0]) and (
        len(parts) == 1 or YEAR.search(parts[1]) or parts[1].strip().lower() == "present")
    if not ok:
        return "dates '%s' need a year on each side, like 'Mar 2019 - Present'" % dates
    return None


def parse_variant(text):
    """-> dict(fm, summary, experience, projects, skills, education). Raises ValueError
    with one line-numbered message per contract violation."""
    fm, body = tracker.frontmatter(text)
    offset = text[:len(text) - len(body)].count("\n")
    body = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), body, flags=re.S)
    data = {"fm": fm, "summary": "", "experience": [], "projects": [], "skills": [], "education": []}
    errors, seen = [], []
    section, role = None, None
    for i, raw in enumerate(body.split("\n")):
        n, line = i + 1 + offset, raw.strip()
        if not line:
            continue
        if line.startswith("## "):
            section, role = line[3:].strip(), None
            if section in SECTIONS:
                seen.append(section)
            else:
                errors.append("line %d: unknown section '## %s' (use %s)" % (n, section, ", ".join(SECTIONS)))
            continue
        if section is None:
            errors.append("line %d: text before the first ## section" % n)
        elif section == "Summary":
            data["summary"] = (data["summary"] + " " + line).strip()
        elif section == "Experience":
            if line.startswith("### "):
                data["experience"].append({"company": line[4:].strip(), "roles": [], "line": n})
                role = None
            elif not data["experience"]:
                errors.append("line %d: put a '### Company' heading before roles" % n)
            elif line.startswith("**"):
                m = ROLE.match(line)
                if not m:
                    errors.append("line %d: role header must be '**Title** | Location | Dates', got: %s" % (n, line))
                    role = None
                    continue
                bad = _check_dates(m.group(3))
                if bad:
                    errors.append("line %d: %s" % (n, bad))
                role = {"title": m.group(1).strip(), "location": m.group(2), "dates": m.group(3),
                        "scope": "", "bullets": []}
                data["experience"][-1]["roles"].append(role)
            elif role is None:
                errors.append("line %d: expected a role header '**Title** | Location | Dates', got: %s" % (n, line))
            elif line.startswith("- "):
                role["bullets"].append(line[2:].strip())
            elif role["scope"] or role["bullets"]:
                errors.append("line %d: only one plain scope line is allowed, right under the role header; "
                              "make this a bullet: %s" % (n, line))
            else:
                role["scope"] = line
        elif section == "Projects":
            name, sep, desc = line[2:].partition(" :: ") if line.startswith("- ") else ("", "", "")
            if not sep:
                errors.append("line %d: project lines look like '- Name :: description', got: %s" % (n, line))
            else:
                data["projects"].append((name.strip(), desc.strip()))
        elif section == "Skills":
            item = line[2:].strip() if line.startswith("- ") else line
            label, sep, rest = item.partition(":")
            data["skills"].append((label.strip(), rest.strip()) if sep else ("", item))
        elif section == "Education":
            data["education"].append(line[2:].strip() if line.startswith("- ") else line)
    for co in data["experience"]:
        if not co["roles"]:
            errors.append("line %d: company '%s' has no role header under it" % (co["line"], co["company"]))
    for req in ("Summary", "Experience"):
        if req not in seen:
            errors.append("missing ## %s" % req)
    if errors:
        raise ValueError("\n".join(errors))
    return data


def _inline(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)


def build_html(cfg, data):
    accent = cfg.get("resume", {}).get("accent") or "#1f4e79"
    if not HEX.match(accent):
        accent = "#1f4e79"
    contact = cfg.get("contact") or {}
    bits = [html.escape(contact[k]) for k in ("email", "phone", "location") if contact.get(k)]
    for link in contact.get("links") or []:
        label = re.sub(r"^https?://(www\.)?", "", link).rstrip("/")
        href = link if re.match(r"^https?://", link) else "https://" + link
        bits.append('<a href="%s">%s</a>' % (html.escape(href), html.escape(label)))
    out = ["""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>%(name)s Resume</title>
<style>
@page { size: Letter; margin: 0.5in; }
body { font-family: 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt; line-height: 1.35; color: #111; margin: 0; }
@media screen { body { max-width: 7.5in; margin: 0 auto; padding: 0.5in; } }
h1 { font-size: 20pt; margin: 0; color: %(accent)s; }
.headline { font-size: 11.5pt; margin: 2pt 0; }
.contact { margin: 0 0 4pt; }
a { color: inherit; text-decoration: none; }
h2 { font-size: 11pt; text-transform: uppercase; letter-spacing: 0.06em; color: %(accent)s;
     border-bottom: 1px solid %(accent)s; margin: 10pt 0 4pt; padding-bottom: 1pt; }
h3 { font-size: 10.5pt; margin: 7pt 0 0; }
p { margin: 0 0 3pt; }
.scope { font-style: italic; }
ul { margin: 2pt 0 4pt; padding-left: 14pt; }
li { margin: 0 0 2pt; break-inside: avoid; }
h2, h3 { break-after: avoid; }
</style></head><body>
<h1>%(name)s</h1>""" % {"name": html.escape(cfg.get("name") or ""), "accent": accent}]
    if cfg.get("headline"):
        out.append('<p class="headline">%s</p>' % html.escape(cfg["headline"]))
    if bits:
        out.append('<p class="contact">%s</p>' % " | ".join(bits))
    out.append("<h2>Summary</h2>\n<p>%s</p>" % _inline(data["summary"]))
    out.append("<h2>Experience</h2>")
    for co in data["experience"]:
        out.append("<h3>%s</h3>" % _inline(co["company"]))
        for r in co["roles"]:
            out.append('<p class="role"><strong>%s</strong> | %s | %s</p>'
                       % (html.escape(r["title"]), html.escape(r["location"]), html.escape(r["dates"])))
            if r["scope"]:
                out.append('<p class="scope">%s</p>' % _inline(r["scope"]))
            if r["bullets"]:
                out.append("<ul>\n%s\n</ul>" % "\n".join("<li>%s</li>" % _inline(b) for b in r["bullets"]))
    if data["projects"]:
        out.append("<h2>Projects</h2>\n<ul>\n%s\n</ul>" % "\n".join(
            "<li><strong>%s</strong>: %s</li>" % (_inline(n), _inline(d)) for n, d in data["projects"]))
    if data["skills"]:
        out.append("<h2>Skills</h2>\n<ul>\n%s\n</ul>" % "\n".join(
            "<li><strong>%s:</strong> %s</li>" % (_inline(l), _inline(i)) if l else "<li>%s</li>" % _inline(i)
            for l, i in data["skills"]))
    if data["education"]:
        out.append("<h2>Education</h2>\n<ul>\n%s\n</ul>" % "\n".join(
            "<li>%s</li>" % _inline(e) for e in data["education"]))
    out.append("</body></html>\n")
    return "\n".join(out)


def print_pdf(browser, html_path, pdf_path):
    """-> None on success, else an error string."""
    err = "unknown error"
    with tempfile.TemporaryDirectory() as profile:
        for headless in ("--headless=new", "--headless"):
            if pdf_path.exists():
                pdf_path.unlink()
            cmd = [browser, headless, "--disable-gpu", "--no-pdf-header-footer",
                   "--user-data-dir=" + profile, "--print-to-pdf=" + str(pdf_path),
                   html_path.resolve().as_uri()]
            try:
                # A print takes seconds. --headless=new can hang when macOS has no usable display
                # (screen locked or asleep); give up fast and let the next mode try.
                r = subprocess.run(cmd, capture_output=True, timeout=20)
            except (subprocess.TimeoutExpired, OSError) as e:
                err = str(e)
                continue
            if r.returncode == 0 and pdf_path.is_file() and pdf_path.stat().st_size:
                return None
            err = (r.stderr or b"").decode("utf-8", "replace").strip()[-300:] or "exit %d" % r.returncode
    return err


def ats_checks(cfg, data, pdf_path):
    """-> (fails, warns) from the PDF's page count and text layer. Skips missing tools."""
    fails, warns = [], []
    if shutil.which("pdfinfo"):
        r = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True)
        m = re.search(r"^Pages:\s+(\d+)", r.stdout, re.M)
        want = cfg.get("resume", {}).get("pages")
        if m and want and int(m.group(1)) > int(want):
            warns.append("PAGES: %s page(s), over the boulder.json resume.pages limit of %s" % (m.group(1), want))
    else:
        warns.append("pdfinfo not found; page count not checked")
    if not shutil.which("pdftotext"):
        warns.append("pdftotext not found; ATS text checks skipped")
        return fails, warns
    text = subprocess.run(["pdftotext", str(pdf_path), "-"], capture_output=True, text=True).stdout
    head = [l for l in text.splitlines() if l.strip()][:6]
    if (cfg.get("name") or "").lower() not in "\n".join(head).lower():
        warns.append("ATS: your name isn't in the first 6 lines of the text layer")
    want = [s for s in SECTIONS if s == "Summary" or s == "Experience" or data[s.lower()]]
    pos = [m.start() if m else -1 for m in
           (re.search(r"^\s*%s\s*$" % s, text, re.M | re.I) for s in want)]
    if -1 in pos or pos != sorted(pos):
        warns.append("ATS: section headings missing or out of order in the text layer")
    if "–" in text or "—" in text:
        fails.append("ATS: en/em dash in the PDF text layer")
    return fails, warns


def run(args):
    vault = config.vault_from_args(args)
    cfg = config.load(vault)
    path = claims.resolve(vault, args.variant)
    if not path.is_file():
        print("variant not found: %s" % path, file=sys.stderr)
        return 2
    if not (cfg.get("name") or "").strip():
        print("GATE-FAIL name is empty in boulder.json; set it (or run boulder interview) first",
              file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8-sig")
    try:
        data = parse_variant(text)
    except ValueError as e:
        print("GATE-FAIL %s doesn't match the variant contract:" % path.name)
        for line in str(e).splitlines():
            print("  " + line)
        return 1
    if not args.skip_claims:
        fails, warns = claims.lint_variant(vault, path)
        for w in warns:
            print("WARN", w)
        for f in fails:
            print("GATE-FAIL", f)
        if fails:
            print("render blocked: fix the claims failures above (or rerun with --skip-claims for a private draft)")
            return 1

    slug = path.stem
    out_dir = Path(args.out) if args.out else Path(vault) / "resume" / "exports" / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    base = re.sub(r"[^A-Za-z0-9]+", "-", cfg["name"]).strip("-") + "-Resume-" + slug
    html_path, pdf_path = out_dir / (base + ".html"), out_dir / (base + ".pdf")
    html_path.write_text(build_html(cfg, data), encoding="utf-8")
    print("wrote %s" % html_path)

    browser = None if args.html_only else doctor.find_browser()
    if not browser:
        if not args.html_only:
            print("WARN no headless Chrome, Chromium, Edge, or Brave found")
        print("PDF: open it and Print > Save as PDF (Letter, margins default, headers and footers off): %s"
              % html_path.resolve().as_uri())
        return 0
    err = print_pdf(browser, html_path, pdf_path)
    if err:
        print("GATE-FAIL the browser couldn't print the PDF: %s" % err)
        print("PDF: open the HTML and Print > Save as PDF instead: %s" % html_path.resolve().as_uri())
        return 1
    print("wrote %s" % pdf_path)
    fails, warns = ats_checks(cfg, data, pdf_path)
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("GATE-FAIL", f)
    if fails:
        return 1
    if data["fm"].get("status") == "draft":
        path.write_text(tracker.set_fm(text, "status", "rendered"), encoding="utf-8")
        print("status: draft -> rendered")
    print("\nDELIVERY")
    print("  JD:  %s" % (data["fm"].get("jd_url") or "(no jd_url in the variant frontmatter)"))
    print("  PDF: %s" % pdf_path.resolve())
    return 0


def add_parser(sub):
    p = sub.add_parser("render", help="render a resume variant to HTML and PDF")
    p.add_argument("variant", help="variant path, or slug under resume/variants/")
    p.add_argument("--out", help="output folder (default: resume/exports/<slug>/)")
    p.add_argument("--skip-claims", action="store_true", help="don't run the claims lint first")
    p.add_argument("--html-only", action="store_true", help="write HTML only, skip the browser")
    p.set_defaults(func=run)
