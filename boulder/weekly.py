"""`weekly`: build the weekly review agenda from the vault."""
import collections
import datetime
import sys
from pathlib import Path

from boulder import config, doctor, tracker


def _bullets(items, empty="none"):
    return "\n".join("- " + i for i in items) if items else "- " + empty


def agenda(vault, today=None):
    today = today or datetime.date.today()
    tpath, ppath = tracker.paths(vault)
    trows = tracker.records(tpath.read_text(encoding="utf-8-sig"))
    prows = tracker.records(ppath.read_text(encoding="utf-8-sig"))

    pcount = collections.Counter(tracker.token_of(r["Status"]) for _, r in prows)
    tcount = collections.Counter(tracker.token_of(r["Status"]) for _, r in trows)
    funnel = ["Pipeline: " + (", ".join("%s %d" % (t, pcount[t]) for t in tracker.PIPELINE_TOKENS if pcount[t]) or "empty"),
              "Tracker: " + (", ".join("%s %d" % (t, tcount[t]) for t in tracker.TRACKER_TOKENS if tcount[t]) or "empty")]

    overdue, due = [], []
    for _, r in trows:
        if tracker.token_of(r["Status"]) in tracker.TERMINAL:
            continue
        d = tracker.parse_date(r["Next check"])
        label = "%s / %s: %s (next: %s)" % (r["Company"], tracker.strip_link(r["Role"]),
                                            r["Next check"], r["Next action"])
        if d is None or d < today:
            overdue.append(label)
        elif (d - today).days <= 2:
            due.append(label)

    aging = []
    for _, r in prows:
        d = tracker.parse_date(r["Sourced"])
        if tracker.token_of(r["Status"]) == "Sourced" and d and (today - d).days > 14:
            aging.append("%s / %s: sourced %d days ago, decide Apply or Pass"
                         % (r["Company"], tracker.strip_link(r["Role"]), (today - d).days))

    rfails, rwarns = tracker.reconcile_report(vault)
    lfails, lwarns = tracker.lint_vault(vault)
    level, focus = doctor.focus_staleness(vault, today)

    no_debrief = []
    for folder in sorted((Path(vault) / "applications").glob("*/")):
        preps = [p for p in folder.glob("*prep*.md") if p.name != "prep-notes.md"]
        if preps and not list(folder.glob("*-debrief.md")):
            no_debrief.append("%s: %d prep file(s), no debrief yet" % (folder.name, len(preps)))

    return """# Weekly review agenda, {today}

## Funnel
{funnel}

## Overdue next checks
{overdue}

## Due in the next 2 days
{due}

## Pipeline aging
{aging}

## Reconcile
{reconcile}

## Lint
{lint}

## Current focus
- {level}: {focus}

## Interviews without a debrief
{debrief}

## Reflect
- What moved this week?
- What did you ship (applications, outreach, prep)?
- What's blocked, and what would unblock it?
- Next week's three priorities:
  1.
  2.
  3.
""".format(today=today, funnel=_bullets(funnel), overdue=_bullets(overdue), due=_bullets(due),
           aging=_bullets(aging),
           reconcile=_bullets(["FAIL " + f for f in rfails] + ["WARN " + w for w in rwarns], "clean"),
           lint=_bullets(["FAIL " + f for f in lfails] + ["WARN " + w for w in lwarns], "clean"),
           level=level, focus=focus, debrief=_bullets(no_debrief))


def run(args):
    vault = config.vault_from_args(args)
    missing = [p.name for p in tracker.paths(vault) if not p.is_file()]
    if missing:
        print("GATE-FAIL missing applications/%s. Run `boulder init` (with --force to add "
              "missing files to an existing vault)." % ", applications/".join(missing), file=sys.stderr)
        return 1
    text = agenda(vault)
    if not args.write:
        print(text)
        return 0
    out = Path(vault) / "weekly-reviews" / ("%s-agenda.md" % datetime.date.today())
    if out.exists():
        print("GATE-FAIL %s already exists; edit it instead" % out, file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("wrote %s" % out)
    return 0


def add_parser(sub):
    p = sub.add_parser("weekly", help="print the weekly review agenda")
    p.add_argument("--write", action="store_true", help="save it to weekly-reviews/YYYY-MM-DD-agenda.md")
    p.set_defaults(func=run)
