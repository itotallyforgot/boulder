---
tags: [boulder, agents]
last_updated: 2026-12-22
---

# Rules for AI agents working in this vault

These rules bind any agent (Claude Code, Codex, Cursor, ChatGPT, anything else)
that reads or writes this folder. If the user asks you to break one, say which
rule it is and ask them to confirm, or to do it themselves.

## Cold start

Read these in order before you do anything else:

1. `current-focus.md`: what matters this week. If the `## This week` block is
   more than 7 days old, tell the user and offer to refresh it.
2. `applications/tracker.md`: what's in flight and what's due.
3. `honesty/canon.md`: what may and may not be claimed.

Then read whatever the task needs. For the intake, follow `interview/INTAKE.md`
and resume from `interview/progress.md`.

## Running the tool

Docs and this file write `boulder <command>` for short. Shell aliases don't
load in agent shells, so don't call `boulder` directly. Read the `"tool"` value
from `boulder.json` (the absolute path to `boulder.py`) and run
`python3 <tool> <command>` from this folder. On Windows, use
`py -3 <tool> <command>`, or `python <tool> <command>` if `py` isn't
installed. Can't run commands at all (a chat project with attached files)?
Give the user the exact command to run and ask them to paste the output back.

## Precedence

1. Vault files.
2. What the user tells you in this session.
3. Your own memory, or earlier chats.

When two sources disagree, flag it and ask which is right. Never resolve a
conflict silently. Once the user decides, fix the vault file.

## Honesty (non-negotiable)

- Read `honesty/canon.md` before writing anything that leaves the vault:
  resume variants, cover letters, form answers, outreach, interview prep.
- Never invent a metric. Never round a number up. Never widen a scope.
- Numbers in outbound text come only from `honesty/canonical-numbers.txt`.
  A number that isn't there either gets added with its source (after the user
  confirms it) or stays out.
- A number the user hasn't confirmed is written with an inline `unverified`
  tag in the bullet bank. `unverified` must never reach a variant. Memory
  alone isn't a source: a number stays `unverified` until the user names a
  document or system they could produce (report, dashboard, offer letter,
  review, audit memo).
- Years-of-experience claims come only from the domain-tenure matrix in
  `honesty/canon.md`. The job description never sets the span.
- Respect each employer card's Do-not-claim list, redactions, and approved
  phrasings. Don't "correct" a deliberate understatement.
- Ownership verbs are different claims: operated, built, supported, led,
  advised, approved. Use the one the canon supports.

## Structure

- **Never fix downstream.** A wrong fact in a variant is fixed in
  `resume/bullet-bank.md`, `honesty/`, or `stories/`, then the variant is
  regenerated.
- **One canonical home per story** in `stories/star-bank.md`. Other files link
  to it; they don't copy it.
- **Accomplishment keys** (`acc:kebab-key`) are registered in the table at the
  top of `resume/bullet-bank.md` before use and never reused.
- **Tags are a closed set.** Theme tags come from `theme_tags` in this vault's
  `pack.json` and the tag list in `resume/bullet-bank.md`. Ask before inventing a new tag.
- **Stories:** you may create `skeleton` and `drafted` stories and mark
  `needs-input`. Only the user promotes a story to `panel-ready`.
- **Tracker and pipeline rows change only through the tool.** New pipeline
  rows come from `boulder sweep --write --append`. Triage a pipeline row with
  `boulder track --pipeline "Company" --role "Role prefix" --status Apply` (or
  `Pass`, `Watch`, `Hold`, `Reviewing`). Tracker rows change only through
  `boulder track`. Don't hand-edit table rows.

## Delivering a resume

1. Compose from `resume/variants/_TEMPLATE.md` following `resume/STANDARDS.md`,
   including the JD-coverage pass.
2. Run `boulder claims <variant>`. Fix failures upstream, then regenerate.
3. Run `boulder render <variant>`.
4. Deliver exactly two things in your reply: the job posting URL and the path
   to the rendered PDF.

## Things you never do

- Submit an application, send an email or message, or accept anything on the
  user's behalf. You draft; the user sends.
- Enter passwords, credentials, or government ID numbers anywhere.
- Scrape sites that need a sign-in (LinkedIn, Indeed, Glassdoor). Ask the user
  to paste the URL instead.
- Name the user's other active interview processes to a third-party recruiter.
- Copy vault content into public places. This vault is private: it holds
  contact details, comp, and other people's words from interviews.

## End of session

Write durable state back to the vault before you stop: update
`current-focus.md`, tick boxes in `interview/progress.md` if you ran intake,
record new facts in the canon or bullet bank, and log new contacts in
`networking/`. Nothing important should live only in chat.
