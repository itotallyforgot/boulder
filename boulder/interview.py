"""`interview`: resumable command-line intake. No AI needed.

Answers land in <vault>/interview/answers.json after every answer. `--apply`
writes all of them into boulder.json, the intake blocks in strategy.md and
targets.md, and role skeletons in resume/bullet-bank.md. The run that first
completes the interview applies every saved answer automatically, including
ones from earlier sittings. Later re-runs apply nothing unless you pass
--apply, so they never undo edits you made to boulder.json by hand.
"""
import json
import re
import sys
from pathlib import Path

from boulder import config

START = "<!-- boulder:intake:start -->"
END = "<!-- boulder:intake:end -->"
INTAKE_SENTENCE = ("Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md. "
                   "Resume from interview/progress.md.")


def _packs(answers):
    return config.list_packs()


def _ladder(answers):
    name = answers.get("basics", {}).get("pack") or ""
    if name not in config.list_packs():
        return []
    return [step["level"] for step in config.load_pack(name).get("seniority_ladder", [])]


# maps_to: a dotted boulder.json path, "strategy.md", or "targets.md" (a tuple for several).
SECTIONS = [
    ("basics", [
        {"key": "name", "prompt": "Your name, as it goes on your resume", "kind": "text",
         "required": True, "maps_to": "name"},
        {"key": "headline", "prompt": "Headline (your current or target title)", "kind": "text",
         "help": "One line under your name. Example: Senior Accountant", "maps_to": "headline"},
        {"key": "email", "prompt": "Email", "kind": "text", "maps_to": "contact.email"},
        {"key": "phone", "prompt": "Phone", "kind": "text", "maps_to": "contact.phone"},
        {"key": "location", "prompt": "Location (City, ST or Remote)", "kind": "text",
         "help": "City and state or region only. Never a street address.",
         "maps_to": "contact.location"},
        {"key": "links", "prompt": "Links (comma-separated)", "kind": "list",
         "help": "LinkedIn, portfolio, GitHub, anything a recruiter should see.",
         "maps_to": "contact.links"},
        {"key": "pack", "prompt": "Industry pack", "kind": "choice", "choices": _packs,
         "required": True, "maps_to": "pack",
         "help": "Sets theme tags, story archetypes, and the seniority ladder. See docs/industries.md."},
    ]),
    ("goals", [
        {"key": "target_titles", "prompt": "Target job titles (comma-separated)", "kind": "list",
         "help": "Two to five titles you'd apply to. Example: Senior Accountant, Accounting Manager",
         "maps_to": "strategy.md"},
        {"key": "seniority_min", "label": "Minimum level", "prompt": "Lowest level you'll consider", "kind": "choice",
         "choices": _ladder, "maps_to": ("search.seniority_min", "strategy.md"),
         "help": "From your pack's seniority ladder. Roles below it score lower."},
        {"key": "timeline", "prompt": "Timeline (when do you want to start?)", "kind": "text",
         "maps_to": "strategy.md"},
    ]),
    ("constraints", [
        {"key": "remote", "label": "Work mode", "prompt": "Work mode", "kind": "choice",
         "choices": ["remote-only", "remote-first", "hybrid-ok", "any"],
         "maps_to": ("search.remote", "strategy.md")},
        {"key": "locations_ok", "label": "Locations", "prompt": "Cities or regions that work (comma-separated)",
         "kind": "list", "maps_to": ("search.locations_ok", "strategy.md")},
        {"key": "countries_ok", "label": "Countries", "prompt": "Countries you can work in (comma-separated)",
         "kind": "list", "maps_to": ("search.countries_ok", "strategy.md"),
         "help": "Two-letter codes are fine: US, CA, GB."},
        {"key": "work_authorization", "prompt": "Work authorization or sponsorship notes",
         "kind": "text", "maps_to": "strategy.md",
         "help": "Optional. Only what application forms will ask."},
        {"key": "deal_breakers", "prompt": "Deal breakers (comma-separated)", "kind": "list",
         "maps_to": "strategy.md"},
        {"key": "exclude_companies", "label": "Excluded companies", "prompt": "Companies to exclude (comma-separated)",
         "kind": "list", "maps_to": ("search.exclude_companies", "strategy.md"),
         "help": "Current and former employers you won't return to, NDA clients, conflicts."},
    ]),
    ("comp", [
        {"key": "comp_floor_base", "label": "Base floor", "prompt": "Base salary floor (number, 0 for none)", "kind": "int",
         "maps_to": ("search.comp_floor_base", "strategy.md"),
         "help": "Optional. Roles posting a base under this score lower. Total comp is judged at apply time."},
        {"key": "comp_currency", "prompt": "Currency", "kind": "text",
         "maps_to": ("search.comp_currency", "strategy.md")},
        {"key": "comp_notes", "prompt": "Comp notes (floors by work mode, equity view)", "kind": "text",
         "maps_to": "strategy.md",
         "help": "Optional. Example: remote base floor lower than onsite; unvalued equity counts as 0."},
    ]),
    ("targets", [
        {"key": "target_companies", "prompt": "Target companies (comma-separated)", "kind": "list",
         "maps_to": "targets.md"},
        {"key": "tier_a_companies", "label": "Tier A companies", "prompt": "Tier A companies, offer-tomorrow (comma-separated)",
         "kind": "list", "maps_to": ("search.tier_a_companies", "targets.md")},
    ]),
]

ROLE_FIELDS = [
    {"key": "employer", "prompt": "  Employer", "kind": "text", "required": True},
    {"key": "title", "prompt": "  Title", "kind": "text", "required": True},
    {"key": "start", "prompt": "  Start (Mon YYYY)", "kind": "text"},
    {"key": "end", "prompt": "  End (Mon YYYY or Present)", "kind": "text", "default": "Present"},
    {"key": "scope", "prompt": "  Scope in one line", "kind": "text",
     "help": "What you owned. Example: close owner for 4 US entities, reporting to the Controller."},
    {"key": "team_size", "prompt": "  Team size (people you worked with or led)", "kind": "int"},
]
ACC_FIELDS = [
    {"key": "metric", "prompt": "    Number that proves it (blank if none)", "kind": "text",
     "help": "Before and after, with a denominator. Example: close from 10 days to 6.5 days."},
    {"key": "source", "prompt": "    Where does that number come from?", "kind": "text",
     "help": "Report, dashboard, review, memory. It stays `unverified` until you confirm it."},
]
MAX_ACCS = 3
SECTION_NAMES = [name for name, _ in SECTIONS] + ["history"]


# ---------- answers file ----------

def answers_path(vault):
    return Path(vault) / "interview" / "answers.json"


def load_answers(vault):
    p = answers_path(vault)
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise SystemExit("%s isn't valid JSON (%s). Fix or delete it, or run with --reset." % (p, e))


def save_answers(vault, answers):
    p = answers_path(vault)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(answers, indent=2) + "\n", encoding="utf-8")


# ---------- asking ----------

def _dests(field):
    m = field.get("maps_to") or ()
    return (m,) if isinstance(m, str) else tuple(m)


def _cfg_get(cfg, path):
    cur = cfg
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _show(value):
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return "" if value is None else str(value)


def _choices(field, answers):
    c = field.get("choices") or []
    return list(c(answers) if callable(c) else c)


def ask_field(field, ask, answers, default=None, out=print):
    """Ask one field until the answer is valid. Enter keeps the default."""
    kind = field.get("kind", "text")
    choices = _choices(field, answers) if kind == "choice" else []
    if kind == "choice" and not choices:
        kind = "text"  # no pack data to choose from: take free text
    label = field["prompt"]
    if choices:
        label += " (%s)" % "/".join(choices)
    if kind == "yesno":
        label += " (y/n)"
    if choices and default not in choices:
        default = choices[1] if len(choices) > 1 and field["key"] == "seniority_min" else None
    shown = _show(default)
    while True:
        raw = ask("%s%s: " % (label, " [%s]" % shown if shown else "")).strip()
        if raw == "?":
            out(field.get("help") or "No extra help for this one. Enter keeps the value in brackets.")
            continue
        if raw == "":
            if default not in (None, "", []):
                return default
            if field.get("required"):
                out("  This one's required.")
                continue
            return [] if kind == "list" else ("" if kind != "int" else None)
        if kind == "list":
            return [] if raw == "-" else [x.strip() for x in raw.split(",") if x.strip()]
        if kind == "int":
            digits = re.sub(r"[,$\s_]", "", raw)
            if digits.isdigit():
                return int(digits)
            out("  Enter a whole number (commas are fine).")
            continue
        if kind == "yesno":
            if raw.lower() in ("y", "yes", "n", "no"):
                return raw.lower().startswith("y")
            out("  Answer y or n.")
            continue
        if kind == "choice":
            lower = [c.lower() for c in choices]
            if raw.isdigit() and 1 <= int(raw) <= len(choices):
                return choices[int(raw) - 1]
            if raw.lower() in lower:
                return choices[lower.index(raw.lower())]
            out("  Pick one of: %s" % ", ".join(choices))
            continue
        return raw


def fill(record, fields, ask, save, answers, cfg=None, redo=False, out=print):
    """Ask every field missing from `record` (all of them if redo), saving after each answer."""
    for f in fields:
        k = f["key"]
        if k in record and not redo:
            continue
        default = record.get(k)
        if default in (None, "", []):
            for d in _dests(f):
                if cfg is not None and not d.endswith(".md"):
                    default = _cfg_get(cfg, d)
                    break
        if default in (None, "", []):
            default = f.get("default")
        record[k] = ask_field(f, ask, answers, default, out)
        save()


def ask_history(hist, ask, save, answers, out=print):
    roles = hist.setdefault("roles", [])
    # finish any role or accomplishment interrupted last time
    for role in roles:
        fill(role, ROLE_FIELDS, ask, save, answers, out=out)
        _ask_accs(role, ask, save, answers, out)
    while not hist.get("done"):
        if roles:
            out("%d role(s) recorded." % len(roles))
        more = ask_field({"prompt": "Add a role?", "kind": "yesno"}, ask, answers, out=out)
        if not more:
            hist["done"] = True
            save()
            break
        role = {}
        roles.append(role)
        fill(role, ROLE_FIELDS, ask, save, answers, out=out)
        _ask_accs(role, ask, save, answers, out)


def _ask_accs(role, ask, save, answers, out):
    accs = role.setdefault("accomplishments", [])
    for acc in accs:
        fill(acc, ACC_FIELDS, ask, save, answers, out=out)
    while not role.get("accs_done") and len(accs) < MAX_ACCS:
        text = ask_field({"prompt": "  Accomplishment %d (blank to finish this role)" % (len(accs) + 1),
                          "kind": "text",
                          "help": "What changed because of you. Example: cut month-end close time "
                                  "by rebuilding the close calendar."}, ask, answers, out=out)
        if not text:
            break
        acc = {"text": text}
        accs.append(acc)
        save()
        fill(acc, ACC_FIELDS, ask, save, answers, out=out)
    role["accs_done"] = True
    save()


def is_complete(answers):
    for name, fields in SECTIONS:
        sec = answers.get(name, {})
        if any(f["key"] not in sec for f in fields):
            return False
    return bool(answers.get("history", {}).get("done"))


def run_interview(vault, ask=input, section=None, reset=False, out=print, session=None):
    """Ask whatever is unanswered (or one section again). Returns the answers dict.
    `session`, if a dict, gets "was_complete" (whether the interview was already complete)."""
    answers = {} if reset and not section else load_answers(vault)
    if reset and section:
        answers.pop(section, None)
    session = {} if session is None else session
    session["was_complete"] = is_complete(answers)
    save = lambda: save_answers(vault, answers)
    save()
    try:
        cfg = config.raw(vault)
    except (OSError, ValueError):
        cfg = None
    out("Enter keeps the value in [brackets]. `?` shows help. Ctrl-C saves and stops; "
        "run again to pick up where you left off.")
    for name, fields in SECTIONS:
        if section and name != section:
            continue
        sec = answers.setdefault(name, {})
        if not section and all(f["key"] in sec for f in fields):
            continue
        out("\n== %s ==" % name)
        fill(sec, fields, ask, save, answers, cfg=cfg, redo=bool(section), out=out)
    if not section or section == "history":
        hist = answers.setdefault("history", {})
        if section:
            hist["done"] = False
        if not hist.get("done") or section:
            out("\n== history ==  (a quick role list; the AI intake goes deeper)")
            ask_history(hist, ask, save, answers, out)
    return answers


# ---------- apply ----------

def _set_cfg(cfg, path, value):
    parts = path.split(".")
    cur = cfg
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value


def _label(field):
    return field.get("label") or field["key"].replace("_", " ").capitalize()


def intake_block(answers, md):
    lines = ["_Written by `boulder interview --apply`. Edit freely; the next apply replaces "
             "everything between these markers._", ""]
    for name, fields in SECTIONS:
        for f in fields:
            v = answers.get(name, {}).get(f["key"])
            if md in _dests(f) and v not in (None, "", []):
                lines.append("- **%s:** %s" % (_label(f), _show(v)))
    return "\n".join(lines)


def replace_block(path, block):
    """Replace the text between the intake markers; add the markers at the end if missing."""
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    new = "%s\n%s\n%s" % (START, block, END)
    if START in text and END in text and text.index(START) < text.index(END):
        text = text[:text.index(START)] + new + text[text.index(END) + len(END):]
    else:
        text = text.rstrip("\n") + ("\n\n" if text.strip() else "") + new + "\n"
    path.write_text(text, encoding="utf-8")


def _kebab(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "role"


def role_heading(role):
    return "## %s: %s (%s - %s)" % (role.get("employer", "").strip(), role.get("title", "").strip(),
                                     role.get("start") or "?", role.get("end") or "?")


def add_role_skeletons(path, roles):
    """Append a skeleton H2 for each role not already in the bullet bank. Returns headings added."""
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else "# Bullet bank\n"
    added = []
    for role in roles:
        if not role.get("employer") or not role.get("title"):
            continue
        prefix = "## %s: %s (" % (role["employer"].strip(), role["title"].strip())
        if any(line.startswith(prefix) for line in text.splitlines()):
            continue
        emp = _kebab(role["employer"])
        n = len(re.findall(r"acc:todo-%s-\d+" % re.escape(emp), text))
        scope = role.get("scope") or "needs-input"
        if role.get("team_size"):
            scope += "; team size %s" % role["team_size"]
        lines = [role_heading(role), "Scope: %s" % scope]
        for acc in role.get("accomplishments", []):
            n += 1
            bullet = "- %s" % acc["text"].rstrip(".")
            if acc.get("metric"):
                bullet += ". Metric: %s" % acc["metric"]
            bullet += ". `acc:todo-%s-%d` `unverified`" % (emp, n)
            bullet += " <!-- source: %s -->" % (acc.get("source") or "not given")
            lines.append(bullet)
        if not role.get("accomplishments"):
            lines.append("- needs-input: accomplishments for this role (intake Phase 2)")
        text = text.rstrip("\n") + "\n\n" + "\n".join(lines) + "\n"
        added.append(lines[0])
    path.write_text(text, encoding="utf-8")
    return added


def tick_cli_items(path):
    path = Path(path)
    if not path.is_file():
        return 0
    text = path.read_text(encoding="utf-8-sig")
    new, n = re.subn(r"^(\s*- )\[ \](.*\(cli\)\s*)$", r"\1[x]\2", text, flags=re.M)
    path.write_text(new, encoding="utf-8")
    return n


def apply(vault, answers, out=print):
    """Write every saved answer into boulder.json and the vault. Prints each boulder.json value it changes."""
    vault = Path(vault)
    cfg = config.raw(vault)
    old_pack = cfg.get("pack")
    changed = []
    for name, fields in SECTIONS:
        for f in fields:
            sec = answers.get(name, {})
            if f["key"] not in sec:
                continue
            v = sec[f["key"]]
            if v is None or (f.get("kind", "text") in ("text", "choice") and v == ""):
                continue
            for d in _dests(f):
                if not d.endswith(".md") and _cfg_get(cfg, d) != v:
                    changed.append("  %s: %s -> %s" % (d, json.dumps(_cfg_get(cfg, d)), json.dumps(v)))
                    _set_cfg(cfg, d, v)
    config.save(vault, cfg)
    out("boulder.json: %d value(s) changed" % len(changed))
    for line in changed:
        out(line)
    if cfg.get("pack") != old_pack and cfg.get("pack") in config.list_packs():
        backup = config.install_pack(vault, cfg["pack"])
        out("pack.json: copied packs/%s.json%s" % (cfg["pack"], " (your edited copy saved as pack.json.bak)"
                                                    if backup else ""))
    for md in ("strategy.md", "targets.md"):
        replace_block(vault / md, intake_block(answers, md))
        out("updated %s (intake block)" % md)
    added = add_role_skeletons(vault / "resume" / "bullet-bank.md",
                               answers.get("history", {}).get("roles", []))
    out("resume/bullet-bank.md: %d role skeleton(s) added" % len(added))
    if is_complete(answers):
        n = tick_cli_items(vault / "interview" / "progress.md")
        out("interview/progress.md: %d (cli) item(s) ticked" % n)
    else:
        out("interview/progress.md: (cli) items stay unticked until every section is answered")


# ---------- command ----------

def add_parser(sub):
    p = sub.add_parser("interview", help="resumable command-line intake (no AI needed)")
    p.add_argument("--section", choices=SECTION_NAMES, help="ask just this section again")
    p.add_argument("--reset", action="store_true",
                   help="clear saved answers (only the --section one, if given) and start over")
    p.add_argument("--apply", action="store_true",
                   help="write saved answers into boulder.json and the vault without asking anything")
    p.set_defaults(func=run)


def run(args, ask=input):
    vault = config.vault_from_args(args)
    if args.apply and not (args.section or args.reset):
        answers = load_answers(vault)
        if not answers:
            print("no saved answers in %s; run `boulder interview` first" % answers_path(vault),
                  file=sys.stderr)
            return 1
    else:
        session = {}
        try:
            answers = run_interview(vault, ask, section=args.section, reset=args.reset, session=session)
        except (KeyboardInterrupt, EOFError):
            print("\nSaved to %s. Run `boulder interview` again to continue." % answers_path(vault))
            return 0
        if not args.apply:
            if not is_complete(answers):
                print("\nSaved. Some sections are still open; run `boulder interview` to continue.")
                return 0
            if session["was_complete"]:
                print("\nSaved. Nothing applied: run `boulder interview --apply` to write your "
                      "answers into boulder.json.")
                return 0
    print()
    apply(vault, answers)
    print("\nNow run the full intake with an AI agent: %s" % INTAKE_SENTENCE)
    print("Then check your setup: boulder doctor")
    return 0
