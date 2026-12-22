"""`claims`: honesty lint for a resume variant against the vault's honesty canon."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from boulder import config, tracker

# Optional ~/$ prefix, digits with commas/dots, optional range, optional unit.
# Group 1 is a consumed boundary so digits glued to a preceding letter or dot (A100, Q4, v1.2) are skipped.
TOKEN = re.compile(r"(^|[^A-Za-z0-9.])([~$]?\d[\d,.]*(?:-[~$]?\d[\d,.]*)?(?:[%+KMBx])?)")
URL = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\w+")
PHONE = re.compile(r"\+?\d{0,2}[\s.-]?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b")
YEAR = re.compile(r"^(19[7-9]\d|20\d\d|2100)$")
STOP = set("""a an and are as at be by for from has have in into is it its of on or our
that the their this to was were with we i my me you your over across per via""".split())


def norm(tok):
    return tok.lstrip("~").rstrip(".,;:").replace(",", "")


def numbers(line):
    """Normalized numeric tokens in a line, skipping URLs, emails, phones, and model numbers."""
    line = PHONE.sub(" ", URL.sub(" ", line))
    out = []
    for m in TOKEN.finditer(line):
        nxt = line[m.end(2):m.end(2) + 1]
        if nxt.isalnum():
            continue  # glued to letters: 5G, 10Mbps, 3D
        tok = norm(m.group(2))
        if tok:
            out.append(tok)
    return out


def exempt(tok, allowed, small=0):
    """Canonical tokens, years 1970-2100, and integers up to `small` (honesty.exempt_small_ints)."""
    if tok in allowed:
        return True
    parts = tok.split("-")
    if all(YEAR.match(p) for p in parts):
        return True
    return tok.isdigit() and int(tok) <= small


SPLIT = re.compile(r"\t+| {2,}")


def read_rows(path, need=1, most=None, fails=None):
    """Rows of an honesty file, skipping blanks and # comments. Fields split on tabs or
    runs of 2+ spaces (editors that expand tabs). A row with fewer than `need` fields
    becomes a FORMAT failure in `fails` and is dropped.
    -> [(line_no, fields, section)] where section is the last `# HEADING` seen."""
    rows, section = [], ""
    if not path.is_file():
        return rows
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.lstrip().startswith("#"):
            section = line.lstrip("# ").strip()
            continue
        if not line.strip():
            continue
        fields = SPLIT.split(line.strip(), maxsplit=(most - 1) if most else 0)
        if len(fields) < need:
            if fails is not None:
                fails.append("FORMAT: %s line %d has %d field(s), needs %d separated by a tab "
                             "(or 2+ spaces): %s" % (path.name, n, len(fields), need, line.strip()[:80]))
            continue
        rows.append((n, fields, section))
    return rows


def resolve(vault, variant):
    p = Path(variant).expanduser()
    if p.is_file():
        return p
    slug = variant[:-3] if variant.endswith(".md") else variant
    return Path(vault) / "resume" / "variants" / (slug + ".md")


def pdf_text(pdf):
    """-> (text, warning). Text is "" when pdftotext is missing or fails."""
    if not shutil.which("pdftotext"):
        return "", "pdftotext not found; PDF text layer not checked"
    r = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True)
    if r.returncode != 0:
        return "", "pdftotext failed on %s: %s" % (pdf, r.stderr.strip()[:200])
    return r.stdout, None


def _compile(pat, label, fails):
    try:
        return re.compile(pat, re.I)
    except re.error as e:
        fails.append("REGEX: bad pattern in %s: /%s/ (%s)" % (label, pat, e))
        return None


def lint_variant(vault, path, pdf=None):
    """-> (fails, warns) lists of "GATE: detail" strings."""
    vault = Path(vault)
    honesty = vault / "honesty"
    fails, warns = [], []
    path = Path(path)
    if not path.is_file():
        return ["RESOLVE: variant not found: %s" % path], []
    _, body = tracker.frontmatter(path.read_text(encoding="utf-8-sig"))
    sources = [("md", body)]
    if pdf:
        text, warn = pdf_text(pdf)
        if warn:
            warns.append("PDF: " + warn)
        if text:
            sources.append(("pdf", text))

    # Header values come from boulder.json; strip them so phone digits, zips etc. aren't "claims".
    cfg = {}
    try:
        cfg = config.raw(vault)
        contact = cfg.get("contact") or {}
        header = [cfg.get("name"), contact.get("email"), contact.get("phone"),
                  contact.get("location")] + list(contact.get("links") or [])
    except (OSError, ValueError):
        header = []
    header = [h for h in header if isinstance(h, str) and h.strip()]

    try:
        small = int((cfg.get("honesty") or {}).get("exempt_small_ints") or 0)
    except (AttributeError, TypeError, ValueError):
        small = 0
    canon_path = honesty / "canonical-numbers.txt"
    allowed = set()
    for _, fields, _ in read_rows(canon_path, 3, 3, fails):
        for tok in numbers(fields[0]) or [norm(fields[0].strip())]:
            allowed.add(tok)
    if not canon_path.is_file():
        fails.append("RESOLVE: %s missing; every number needs a canonical source" % canon_path)
    banned = []
    for n, f, _ in read_rows(honesty / "banned-claims.txt", 2, 2, fails):
        rx = _compile(f[0], "banned-claims.txt line %d" % n, fails)
        if rx:
            banned.append((rx, f[1].strip()))
    if not (honesty / "banned-claims.txt").is_file():
        warns.append("BANNED: honesty/banned-claims.txt missing; banned-phrase check skipped")
    watch = []
    for n, f, _ in read_rows(honesty / "watch-claims.txt", 2, 2, fails):
        rx = _compile(f[0], "watch-claims.txt line %d" % n, fails)
        if rx:
            watch.append((rx, f[1].strip()))
    scoped = []
    for n, f, _ in read_rows(honesty / "scoped-claims.txt", 2, 3, fails):
        claim = _compile(f[0], "scoped-claims.txt line %d" % n, fails)
        qual = _compile(f[1], "scoped-claims.txt line %d" % n, fails)
        window = int(f[2]) if len(f) > 2 and f[2].strip().isdigit() else 120
        if claim and qual:
            scoped.append((claim, qual, window))

    for label, text in sources:
        for h in header:
            text = text.replace(h, " ")
        flagged = set()
        for n, line in enumerate(text.splitlines(), 1):
            where = "%s:%d" % (label, n)
            if "lint-allow" not in line:
                for rx, reason in banned:
                    if rx.search(line):
                        fails.append("BANNED: %s: %s (%s)" % (where, line.strip()[:120], reason))
            if re.search(r"\bunverified\b", line, re.I):
                fails.append("UNVERIFIED: %s: %s" % (where, line.strip()[:120]))
            if "–" in line or "—" in line:
                fails.append("DASHES: %s: en/em dash: %s" % (where, line.strip()[:120]))
            for tok in numbers(line):
                if not exempt(tok, allowed, small) and (label, tok) not in flagged:
                    flagged.add((label, tok))
                    fails.append("NUMBERS: %s: '%s' isn't in canonical-numbers.txt: %s"
                                 % (where, tok, line.strip()[:120]))
        flat = re.sub(r"\s+", " ", text)
        for claim, qual, window in scoped:
            for m in claim.finditer(flat):
                ctx = flat[max(0, m.start() - window):m.end() + window]
                if not qual.search(ctx):
                    fails.append("SCOPED: %s: '%s' needs /%s/ within %d chars"
                                 % (label, m.group(0), qual.pattern, window))
        for rx, question in watch:
            for m in rx.finditer(flat):
                warns.append("WATCH: %s: '%s': %s" % (label, m.group(0), question))
    return fails, warns


def _sentences(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "**", "|", "---")):
            continue
        line = re.sub(r"^[-*]\s+", "", line)
        out += [s for s in re.split(r"(?<=[.!?])\s+", line) if s.strip()]
    return out


def _words(s):
    return set(w for w in re.findall(r"[a-z0-9$%~]+", s.lower()) if w not in STOP)


def novel(vault, path, threshold=0.35):
    """Variant sentences that don't resemble anything in the bullet bank or master resume."""
    corpus = []
    for name in ("bullet-bank.md", "master-resume.md"):
        p = Path(vault) / "resume" / name
        if p.is_file():
            corpus += [_words(s) for s in _sentences(tracker.frontmatter(p.read_text(encoding="utf-8-sig"))[1])]
    corpus = [c for c in corpus if c]
    out = []
    _, body = tracker.frontmatter(Path(path).read_text(encoding="utf-8-sig"))
    for s in _sentences(body):
        w = _words(s)
        if len(w) < 4:
            continue
        best = max((len(w & c) / len(w | c) for c in corpus), default=0.0)
        if best < threshold:
            out.append("NOVEL: %.2f: %s" % (best, s[:140]))
    return out


def run(args):
    vault = config.vault_from_args(args)
    path = resolve(vault, args.variant)
    if not path.is_file():
        print("variant not found: %s" % path, file=sys.stderr)
        return 2
    fails, warns = lint_variant(vault, path, args.pdf)
    if args.novel:
        warns += novel(vault, path)
    print("claims: %s" % path)
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("GATE-FAIL", f)
    print("CLAIMS %s: %d failure(s), %d warning(s)" % ("FAIL" if fails else "PASS", len(fails), len(warns)))
    return 1 if fails else 0


def add_parser(sub):
    p = sub.add_parser("claims", help="honesty lint a resume variant (numbers, banned claims, dashes)")
    p.add_argument("variant", help="variant path, or slug under resume/variants/")
    p.add_argument("--pdf", help="also check this PDF's text layer (needs pdftotext)")
    p.add_argument("--novel", action="store_true",
                   help="warn on sentences that don't resemble your bullet bank or master resume")
    p.set_defaults(func=run)
