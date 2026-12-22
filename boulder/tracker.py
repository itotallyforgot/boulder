"""`track`, `lint`, `reconcile`: the pipeline and tracker tables.

Cells are addressed by header name, never by position, and `\\|` inside a cell
is an escaped pipe (the tracker Status cell is `Token\\| free text`).
"""
import collections
import datetime
import re
import sys
from pathlib import Path

from boulder import config

TRACKER_COLS = ["Company", "Role", "Status", "Source", "Referral", "Owner",
                "Next action", "Next check", "Last touch"]
PIPELINE_COLS = ["Company", "Role", "Channel", "Fit", "Comp", "Mode", "Notes",
                 "Status", "Next action", "Sourced"]
TRACKER_TOKENS = ["Applied", "Screen", "Interviewing", "Final", "Offer",
                  "Accepted", "Rejected", "Withdrawn", "Ghosted"]
TERMINAL = {"Accepted", "Rejected", "Withdrawn", "Ghosted"}
PIPELINE_TOKENS = ["Sourced", "Reviewing", "Watch", "Hold", "Apply", "Pass", "Closed"]

PIPE = re.compile(r"(?<!\\)\|")
ISO = re.compile(r"^(\d{4}-\d{2}-\d{2})\b")
SEPARATOR = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$")


# ---------- markdown helpers (shared with weekly, doctor, render) ----------

def split_row(line):
    """Cells of a table row. `\\|` stays inside its cell, escapes kept as written."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in PIPE.split(s)]


def join_row(cells):
    return "| " + " | ".join(cells) + " |"


def esc(value):
    """Escape bare pipes so a value can't split its cell."""
    return PIPE.sub(r"\\|", value)


def strip_link(s):
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s).strip()


def kebab(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def parse_date(s):
    m = ISO.match((s or "").strip())
    if not m:
        return None
    try:
        return datetime.date.fromisoformat(m.group(1))
    except ValueError:
        return None


def read_table(text):
    """First table whose header has a Company column.

    Returns (lines, cols, rows, end): rows = [(line_index, cells)] (blank rows
    skipped), end = index just past the table. cols is None if no table."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.lstrip().startswith("|") and "Company" in split_row(line):
            j = i + 2 if i + 1 < len(lines) and SEPARATOR.match(lines[i + 1]) else i + 1
            rows = []
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                cells = split_row(lines[j])
                if any(cells):
                    rows.append((j, cells))
                j += 1
            return lines, split_row(line), rows, j
    return lines, None, [], len(lines)


def records(text):
    """[(line_no, {col: cell})] for well-formed rows only."""
    _, cols, rows, _ = read_table(text)
    if not cols:
        return []
    return [(i + 1, dict(zip(cols, c))) for i, c in rows if len(c) == len(cols)]


def token_of(cell):
    cell = (cell or "").strip()
    return re.split(r"\\\||\s", cell, maxsplit=1)[0] if cell else ""


def frontmatter(text):
    """-> (dict, body). Reads flat `key: value` lines; strips ` # comments` and quotes."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    fm = {}
    for line in text[3:end].splitlines():
        k, sep, v = line.partition(":")
        if sep and k.strip() and not line[:1].isspace() and not line.startswith("#"):
            v = re.sub(r"\s+#.*$", "", v.strip())
            fm[k.strip()] = v.strip().strip("\"'")
    body = text[end + 4:]
    nl = body.find("\n")
    return fm, (body[nl + 1:] if nl >= 0 else "")


def set_fm(text, key, value):
    """Replace a frontmatter value in place (keeps any trailing comment). No-op if absent."""
    fm, body = frontmatter(text)
    if key not in fm:
        return text
    head = text[:len(text) - len(body)]
    head = re.sub(r"^(%s:[ \t]*)[^\s#]*" % re.escape(key),
                  lambda m: m.group(1) + str(value), head, count=1, flags=re.M)
    return head + body


# ---------- lint ----------

def _header_problem(cols, want):
    if cols is None:
        return "no table with a Company header"
    missing = [c for c in want if c not in cols]
    if missing or len(cols) != len(want):
        return "header has %d columns, want %d (%s); missing: %s" % (
            len(cols), len(want), " | ".join(want), ", ".join(missing) or "none")
    return None


def lint_tracker(text, today=None):
    """-> (fails, warns), each a list of "[Gn] ..." strings."""
    today = today or datetime.date.today()
    fails, warns = [], []
    _, cols, rows, _ = read_table(text)
    problem = _header_problem(cols, TRACKER_COLS)
    if problem:
        return ["[G1] " + problem], []
    ix = {c: i for i, c in enumerate(cols)}
    newest = None
    for li, c in rows:
        if len(c) != len(cols):
            fails.append("[G1] line %d: %d cells, want 9" % (li + 1, len(c)))
            continue
        cell = lambda name: c[ix[name]]
        label = "line %d (%s / %s)" % (li + 1, cell("Company"), strip_link(cell("Role"))[:40])
        m = re.match(r"^(\w+)\\\|", cell("Status"))
        if not m or m.group(1) not in TRACKER_TOKENS:
            fails.append("[G2] %s: Status must start with Token\\| using one of %s, got '%s'"
                         % (label, ", ".join(TRACKER_TOKENS), cell("Status")[:40]))
            continue
        token = m.group(1)
        owner, action, check = cell("Owner"), cell("Next action"), cell("Next check")
        if len(owner) > 40 or "**" in owner:
            fails.append("[G6] %s: Owner holds narrative (%d chars); columns look shifted"
                         % (label, len(owner)))
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", action):
            fails.append("[G6] %s: Next action is a bare date '%s'; columns look shifted"
                         % (label, action))
        touch = parse_date(cell("Last touch"))
        if touch and touch <= today and (newest is None or touch > newest):
            newest = touch
        if token in TERMINAL:
            if check != "-":
                fails.append("[G3] %s: terminal row (%s) should carry '-' in Next check, got '%s'"
                             % (label, token, check[:20]))
            continue
        d = parse_date(check)
        if d is None:
            fails.append("[G3] %s: open row (%s) needs an ISO Next check, got '%s'"
                         % (label, token, check[:20]))
            continue
        overdue = (today - d).days
        if overdue > 2:
            fails.append("[G4] %s: Next check %s is %d days past" % (label, d, overdue))
        elif overdue >= 1:
            warns.append("[G4] %s: Next check %s is %d day(s) past, act now" % (label, d, overdue))
    fm, _ = frontmatter(text)
    updated = parse_date(fm.get("last_updated", ""))
    if updated is None:
        warns.append("[G5] frontmatter last_updated missing or not ISO")
    elif newest and newest > updated:
        fails.append("[G5] frontmatter last_updated %s is older than newest Last touch %s"
                     % (updated, newest))
    return fails, warns


def lint_pipeline(text, today=None):
    today = today or datetime.date.today()
    fails, warns = [], []
    _, cols, rows, _ = read_table(text)
    problem = _header_problem(cols, PIPELINE_COLS)
    if problem:
        return ["[P1] " + problem], []
    ix = {c: i for i, c in enumerate(cols)}
    for li, c in rows:
        if len(c) != len(cols):
            fails.append("[P1] line %d: %d cells, want 10" % (li + 1, len(c)))
            continue
        label = "line %d (%s / %s)" % (li + 1, c[ix["Company"]], strip_link(c[ix["Role"]])[:40])
        token = token_of(c[ix["Status"]])
        if token not in PIPELINE_TOKENS:
            fails.append("[P2] %s: Status '%s' is not one of %s"
                         % (label, c[ix["Status"]][:30], ", ".join(PIPELINE_TOKENS)))
        d = parse_date(c[ix["Sourced"]])
        if d is None:
            fails.append("[P3] %s: Sourced needs an ISO date, got '%s'" % (label, c[ix["Sourced"]][:20]))
            continue
        age = (today - d).days
        if token == "Sourced" and age > 30:
            warns.append("[P4] %s: Sourced %d days ago; mark it Pass or Apply" % (label, age))
        elif token == "Sourced" and age > 14:
            warns.append("[P4] %s: Sourced %d days ago and still unreviewed" % (label, age))
    return fails, warns


def paths(vault):
    apps = Path(vault) / "applications"
    return apps / "tracker.md", apps / "pipeline.md"


def lint_vault(vault):
    """-> (fails, warns) with a file label on every line, for both tables."""
    fails, warns = [], []
    for path, fn in zip(paths(vault), (lint_tracker, lint_pipeline)):
        if not path.is_file():
            fails.append("%s: missing (run `boulder init` to create it)" % path.name)
            continue
        f, w = fn(path.read_text(encoding="utf-8-sig"))
        fails += ["%s %s" % (path.name, x) for x in f]
        warns += ["%s %s" % (path.name, x) for x in w]
    return fails, warns


def run_lint(args):
    fails, warns = lint_vault(config.vault_from_args(args))
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("GATE-FAIL", f)
    print("LINT %s: %d failure(s), %d warning(s)" % ("FAIL" if fails else "PASS", len(fails), len(warns)))
    return 1 if fails else 0


# ---------- reconcile ----------

def _key(company, role):
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", strip_link(s).lower()).strip()
    return norm(company), norm(role)


def reconcile_report(vault):
    tracker_path, pipeline_path = paths(vault)
    missing = [p.name for p in (tracker_path, pipeline_path) if not p.is_file()]
    if missing:
        return ["missing %s (run `boulder init`)" % ", ".join(missing)], []
    fails, warns = [], []
    pipe = {}
    for n, r in records(pipeline_path.read_text(encoding="utf-8-sig")):
        tok = token_of(r["Status"])
        if tok not in PIPELINE_TOKENS:
            fails.append("pipeline.md line %d: unknown status '%s'" % (n, tok))
        pipe[_key(r["Company"], r["Role"])] = (n, tok, r)
    dirs = [d.name for d in (Path(vault) / "applications").iterdir() if d.is_dir()]
    tracked = set()
    for n, r in records(tracker_path.read_text(encoding="utf-8-sig")):
        tok = token_of(r["Status"])
        key = _key(r["Company"], r["Role"])
        tracked.add(key)
        label = "%s / %s" % (r["Company"], strip_link(r["Role"]))
        if tok not in TRACKER_TOKENS:
            fails.append("tracker.md line %d: unknown status '%s'" % (n, tok))
        if key in pipe:
            ptok = pipe[key][1]
            if tok in TERMINAL and ptok not in ("Closed", "Pass"):
                fails.append("%s: tracker says %s but pipeline still says %s (set it Closed)"
                             % (label, tok, ptok))
            elif ptok in ("Sourced", "Reviewing"):
                fails.append("%s: in the tracker but pipeline still says %s (set it Apply)"
                             % (label, ptok))
        company = kebab(r["Company"])
        slug = kebab(r["Company"] + " " + strip_link(r["Role"]))
        if company and slug not in dirs and not any(d.startswith(company) for d in dirs):
            warns.append("%s: no applications/%s/ folder (boulder new-app %s)" % (label, slug, slug))
    for key, (n, tok, r) in pipe.items():
        if tok == "Apply" and key not in tracked:
            warns.append("%s / %s: pipeline says Apply but there's no tracker row"
                         % (r["Company"], strip_link(r["Role"])))
    return fails, warns


def run_reconcile(args):
    fails, warns = reconcile_report(config.vault_from_args(args))
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("GATE-FAIL", f)
    print("RECONCILE %s: %d failure(s), %d warning(s)" % ("FAIL" if fails else "PASS", len(fails), len(warns)))
    return 1 if fails else 0


# ---------- track ----------

def _kv(s):
    if "=" not in s:
        raise ValueError("expected COL=VALUE, got %r" % s)
    k, v = s.split("=", 1)
    return k.strip(), v.strip()


def _swap_token(cell, new, escaped):
    if escaped:
        tok, sep, rest = cell.partition("\\|")
        if sep:
            return new + "\\|" + rest
        return new + "\\|" + ("" if tok.strip() in TRACKER_TOKENS else (" " + cell if cell else ""))
    tok = token_of(cell)
    if tok in PIPELINE_TOKENS:
        return new + cell.strip()[len(tok):]
    return new + (" " + cell if cell else "")


def _nudge_days(args):
    try:
        return int(config.raw(config.vault_from_args(args))["tracker"]["nudge_days"][0])
    except (SystemExit, Exception):
        return config.DEFAULTS["tracker"]["nudge_days"][0]


def run_track(args):
    pipeline = args.pipeline
    want, tokens, lint = ((PIPELINE_COLS, PIPELINE_TOKENS, lint_pipeline) if pipeline
                          else (TRACKER_COLS, TRACKER_TOKENS, lint_tracker))
    if args.file:
        path = Path(args.file)
    else:
        path = paths(config.vault_from_args(args))[1 if pipeline else 0]
    if not path.is_file():
        print("GATE-FAIL %s not found (run `boulder init`)" % path, file=sys.stderr)
        return 1
    if args.status and args.status not in tokens:
        print("--status must be one of: %s" % ", ".join(tokens), file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8-sig")
    lines, cols, rows, end = read_table(text)
    problem = _header_problem(cols, want)
    if problem:
        print("GATE-FAIL %s: %s" % (path.name, problem), file=sys.stderr)
        return 1
    ix = {c: i for i, c in enumerate(cols)}
    today = datetime.date.today()
    nudge = _nudge_days(args)
    try:
        sets = [_kv(s) for s in args.set]
        prepends = [_kv(s) for s in args.prepend]
        appends = [_kv(s) for s in args.append]
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    for k, _ in sets + prepends + appends:
        if k not in ix:
            print("unknown column %r; columns are: %s" % (k, " | ".join(cols)), file=sys.stderr)
            return 2
    if any(k == "Status" for k, _ in sets):
        print("--set Status is refused: use --status TOKEN (and --prepend/--append Status=TEXT)",
              file=sys.stderr)
        return 2
    explicit = {k for k, _ in sets}

    if args.new:
        if not args.role:
            print("--new needs --role", file=sys.stderr)
            return 2
        key = _key(args.new, args.role)
        if any(_key(c[ix["Company"]], c[ix["Role"]]) == key for _, c in rows if len(c) == len(cols)):
            print("a row for %s / %s already exists; edit it instead" % (args.new, args.role),
                  file=sys.stderr)
            return 1
        c = ["-"] * len(cols)
        c[ix["Company"]] = esc(args.new.strip())
        role = esc(args.role.strip())
        c[ix["Role"]] = "[%s](%s)" % (role, args.url.strip()) if args.url else role
        if pipeline:
            c[ix["Status"]] = args.status or "Sourced"
            c[ix["Channel"]] = esc(args.source) if args.source else "-"
            c[ix["Next action"]] = "Review the posting"
            c[ix["Sourced"]] = today.isoformat()
        else:
            status = args.status or "Applied"
            c[ix["Status"]] = "%s\\| added %s" % (status, today)
            c[ix["Source"]] = esc(args.source) if args.source else "-"
            c[ix["Next action"]] = "Follow up if no reply"
            c[ix["Next check"]] = "-" if status in TERMINAL else (
                today + datetime.timedelta(days=3 if status == "Offer" else nudge)).isoformat()
        args.status = None  # already applied
        li = end
        lines.insert(li, join_row(c))
    else:
        company = args.show or args.company
        if not company:
            print("give COMPANY (to edit), --show COMPANY, or --new COMPANY --role ROLE",
                  file=sys.stderr)
            return 2
        role = (args.role or "").lstrip("[").lower()
        hits = [(li, c) for li, c in rows
                if c[ix["Company"]].lower().startswith(company.lower())
                and (not role or strip_link(c[ix["Role"]]).lower().startswith(role))]
        if len(hits) != 1:
            print("%d rows match company=%r role=%r; use --role to narrow it"
                  % (len(hits), company, args.role), file=sys.stderr)
            for li, c in hits:
                print("  line %d: %s | %s" % (li + 1, c[ix["Company"]], c[ix["Role"]]), file=sys.stderr)
            return 1
        li, c = hits[0]
        if len(c) != len(cols):
            print("line %d has %d cells, want %d; fix it by hand first" % (li + 1, len(c), len(cols)),
                  file=sys.stderr)
            return 1
        if args.show:
            print("%s line %d" % (path.name, li + 1))
            for name, val in zip(cols, c):
                print("  %-12s %s" % (name, val))
            return 0

    if args.status:
        c[ix["Status"]] = _swap_token(c[ix["Status"]], args.status, not pipeline)
        if not pipeline and "Next check" not in explicit:
            if args.status in TERMINAL:
                c[ix["Next check"]] = "-"
            else:
                days = 3 if args.status == "Offer" else nudge
                c[ix["Next check"]] = (today + datetime.timedelta(days=days)).isoformat()
    for k, v in sets:
        c[ix[k]] = esc(v)
    for k, v in prepends:
        if k == "Status":
            tok, sep, rest = c[ix[k]].partition("\\|")
            c[ix[k]] = ("%s%s %s %s" % (tok, sep or " ", esc(v), rest.strip())).rstrip()
        else:
            c[ix[k]] = ("%s %s" % (esc(v), c[ix[k]])).strip()
    for k, v in appends:
        c[ix[k]] = ("%s %s" % (c[ix[k]], esc(v))).strip()
    if not pipeline and "Last touch" not in explicit:
        c[ix["Last touch"]] = today.isoformat()
    if len(split_row(join_row(c))) != len(cols):
        print("refusing to write: row would have %d cells, want %d"
              % (len(split_row(join_row(c))), len(cols)), file=sys.stderr)
        return 1

    lines[li] = join_row(c)
    out = set_fm("\n".join(lines), "last_updated", today.isoformat())
    fails, warns = lint(out)
    structural = [f for f in fails if not f.startswith("[G4]")]
    # line numbers shift on --new, so compare failures with them masked out
    mask = lambda fs: collections.Counter(re.sub(r"line \d+", "line N", f) for f in fs)
    added = mask(structural) - mask(f for f in lint(text)[0] if not f.startswith("[G4]"))
    if added:
        for f in structural:
            if mask([f]) & added:
                print("GATE-FAIL", path.name, f, file=sys.stderr)
        print("refusing to write %s: this edit would add %d structural failure(s); file unchanged"
              % (path.name, sum(added.values())), file=sys.stderr)
        return 1
    path.write_text(out, encoding="utf-8")
    print("%s line %d: %s | %s" % ("added" if args.new else "updated", li + 1,
                                    c[ix["Company"]], strip_link(c[ix["Role"]])[:60]))
    for w in warns + [f for f in fails if f.startswith("[G4]")]:
        print("WARN", path.name, w)
    for f in structural:
        print("GATE-FAIL", path.name, f)
    if structural:
        print("lint: %d structural failure(s) were already in the file before this edit" % len(structural))
        return 1
    print("lint: structural gates pass")
    return 0


def add_parser(sub):
    p = sub.add_parser("track", help="add or edit a tracker (or pipeline) row safely",
                       description="Edit rows by column name. Examples: "
                       "`boulder track Acme --status Screen`, "
                       "`boulder track --new \"Acme Corp\" --role \"Senior Accountant\" --url URL`.")
    p.add_argument("company", nargs="?", help="company prefix of the row to edit (case-insensitive)")
    p.add_argument("--show", metavar="COMPANY", help="print the matching row")
    p.add_argument("--new", metavar="COMPANY", help="add a row (needs --role)")
    p.add_argument("--role", help="role prefix to narrow a match, or the full role with --new")
    p.add_argument("--status", help="change only the status token")
    p.add_argument("--set", action="append", default=[], metavar="COL=VALUE")
    p.add_argument("--prepend", action="append", default=[], metavar="COL=TEXT")
    p.add_argument("--append", action="append", default=[], metavar="COL=TEXT")
    p.add_argument("--source", help="with --new: where you found it")
    p.add_argument("--url", help="with --new: posting URL (Role becomes a link)")
    p.add_argument("--file", help="table file to edit (default: applications/tracker.md)")
    p.add_argument("--pipeline", action="store_true", help="edit applications/pipeline.md instead")
    p.set_defaults(func=run_track)

    p = sub.add_parser("lint", help="check tracker.md and pipeline.md for broken rows and stale dates")
    p.set_defaults(func=run_lint)

    p = sub.add_parser("reconcile", help="cross-check pipeline.md against tracker.md")
    p.set_defaults(func=run_reconcile)
