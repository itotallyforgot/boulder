---
tags: [boulder, start]
last_updated: 2026-12-22
---

# Start here

This folder is your job search. Everything Boulder knows lives in these Markdown
and text files. You own them, you can read them, and you can edit them by hand.
The `boulder` command reads and writes them; it keeps no state of its own.

Give this page ten minutes.

## How the pieces fit

```
LIBRARY    resume/master-resume.md, resume/bullet-bank.md, stories/, honesty/
   |       the durable asset: every real accomplishment, once, with its proof
PROSPECT   sweeps/registry.md -> boulder sweep -> applications/pipeline.md
   |       roles you found, scored before you spend time on them
COMPOSE    resume/variants/<slug>.md
   |       one resume per job, pulled from the library, never invented
RENDER     boulder claims, boulder render -> resume/exports/
   |       honesty lint, then a PDF
TRACK      applications/tracker.md, applications/<slug>/
           what you applied to, where it stands, what happens next
```

The one rule that keeps this honest: **never fix a downstream file to cover an
upstream mistake.** A wrong number in a variant gets fixed in
`resume/bullet-bank.md` and `honesty/canonical-numbers.txt`, then the variant
gets regenerated.

## Order of operations

1. **Run the intake.** Either:
   - With an AI agent (best): open this folder in Claude Code, Codex, Cursor, or a
     ChatGPT or Claude project with these files attached, and paste:
     `Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md. Resume from interview/progress.md.`
   - Without AI: run `boulder interview`. It covers the basics (contact, goals,
     constraints, comp, target companies, a role list) and writes them into
     `boulder.json`, `strategy.md`, `targets.md`, and `resume/bullet-bank.md`
     when you complete it (or whenever you run `boulder interview --apply`).
     Then run the full intake with an agent later, or by hand following
     `interview/INTAKE.md`.
2. **Check the vault.** `boulder doctor`.
3. **Fill the honesty canon.** `honesty/canon.md` and
   `honesty/canonical-numbers.txt`. The intake walks you through it. Nothing
   outbound should be written before this exists.
4. **Add companies to sweep.** `boulder probe "Example Co" --append`, then
   `boulder sweep --write --append` to save the report and add passing roles
   to `applications/pipeline.md`.
5. **Triage the pipeline.** Read each new row in `applications/pipeline.md`,
   then set its status with the tool, for example
   `boulder track --pipeline "Example Co" --role "Senior" --status Apply`
   (or `Pass`, `Watch`, `Hold`, `Reviewing`).
6. **Apply.** `boulder new-app`, compose a variant from
   `resume/variants/_TEMPLATE.md`, run `boulder claims` and `boulder render`,
   then you submit the application yourself. Record it with `boulder track`.
7. **Keep the week honest.** Update the `## This week` block in
   `current-focus.md` and run `boulder weekly` once a week.

## Where things live

| File | What it holds |
|---|---|
| `current-focus.md` | This week's priorities. Stale after 7 days. |
| `strategy.md` | Goal, level, positioning, constraints, comp floors. |
| `targets.md` | Target roles, target companies and tiers, exclusions. |
| `honesty/` | What you may claim, which numbers you may print, what you must never say. |
| `resume/` | Master resume, bullet bank, standards, variants, exports. |
| `stories/` | Interview stories and the coverage matrix. |
| `applications/` | Pipeline, tracker, form answers, one folder per application. |
| `sweeps/` | Company boards to sweep and dated sweep logs. |
| `interview-prep/` | Templates for round prep and debriefs. |
| `networking/` | People, conversations, outreach templates. |
| `weekly-reviews/` | One file per weekly review. |

## Privacy

This vault holds your contact details, comp history, and interview notes. Keep
it private. Never push it to a public repo or put it in a shared folder.
