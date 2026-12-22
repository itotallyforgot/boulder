# Working with AI agents

Boulder works without AI. With an agent it gets much faster: the agent runs your intake, drafts variants from your bank, preps rounds, and turns transcripts into debriefs. The vault tells the agent the rules.

The AI provider sees what you share with it, including your resume, comp, work authorization, and transcripts. Read [privacy.md](privacy.md) before you start.

## What works

- **Claude Code** and **Codex:** open a terminal in your vault folder and start the agent there. They read `CLAUDE.md` / `AGENTS.md` and can run Boulder commands.
- **Cursor** (or another editor with an agent): open the vault folder as the workspace.
- **ChatGPT or Claude projects with files:** upload the vault files you need for the task. These can't write files or run commands, so the intake runs in chat-only mode: the agent gives you complete files (path plus full contents) to paste into your vault, and names the commands for you to run (`boulder claims`, `boulder render`). You paste the output back. Re-attach changed files at the start of each session.

## How agents run the tool

Your `boulder` alias lives in your shell profile, and agent shells don't load it. So agents read `"tool"` from `boulder.json` (the absolute path to `boulder.py`, written by `init`) and run `python3 <tool> <command>` from the vault folder. On Windows that's `py -3 <tool> <command>`, or `python <tool> <command>` if `py` isn't installed. `AGENTS.md` tells them this. If you move the Boulder code folder, update `"tool"` in `boulder.json`.

## How the agent knows the rules

`AGENTS.md` at the vault root holds the binding rules. `CLAUDE.md` just points at it. The short version:

- Cold start reads `current-focus.md`, then `applications/tracker.md`, then `honesty/canon.md`.
- Precedence: vault files, then what you say in the current session, then the agent's memory. Conflicts are flagged and you decide; never resolved silently.
- Read the honesty canon before writing anything that leaves the vault.
- Never invent or round up a metric. Numbers come only from `honesty/canonical-numbers.txt`. Unconfirmed numbers get marked `unverified`, and memory alone doesn't confirm one.
- Fix upstream (bank, canon), never downstream (variant).
- Tracker and pipeline rows change only through the tool: `boulder sweep --write --append` adds pipeline rows, `boulder track --pipeline` triages them, and `boulder track` edits the tracker.
- Ask before creating a new tag. Never promote a story to `panel-ready`.
- Never send messages, submit applications, or enter credentials for you.
- Run `boulder claims` and `boulder render` before delivering. Delivery is the job posting link plus the PDF path.
- Write durable state back to the vault before the session ends.

If an agent breaks a rule, point at the line in `AGENTS.md`. If it keeps happening, make the rule more specific there.

## Starter prompts

Copy these. Swap in your details.

**Intake**

> Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md. Resume from interview/progress.md.

**Daily sweep triage**

> Read AGENTS.md. Run `boulder sweep --write --append`, then go through every `Sourced` row in applications/pipeline.md. For each, read the posting and recommend Apply, Watch, or Pass with one line of reasoning tied to strategy.md and targets.md. Don't change any status until I confirm; then set each one with `boulder track --pipeline`.

**Compose a variant**

> Read AGENTS.md and resume/STANDARDS.md. Build a variant for this job: <URL>. Follow the compose procedure, show me the JD-coverage table (ANSWERED/THIN/ABSENT) before you finalize, run `boulder claims` and `boulder render`, and give me the job link and the PDF path.

**Interview prep**

> Read AGENTS.md. I have a <round> with <interviewer, title> at <company> on <date>. Create a prep doc from interview-prep/TEMPLATE-round-prep.md in applications/<slug>/. Fill GUARDRAILS only with claims you can source from the canon or bullet bank.

**Debrief from a transcript**

> Read AGENTS.md. Here's the transcript: applications/<slug>/transcripts/<file>.md. Fill interview-prep/TEMPLATE-debrief.md for this round. In the facts table, compare every factual claim I made against the canon and flag mismatches. List what needs to propagate, but don't edit the canon without asking me.

**Weekly review**

> Read AGENTS.md. Run `boulder lint`, `boulder reconcile`, and `boulder weekly`. Draft this week's review in weekly-reviews/ using the prompts in weekly-reviews/README.md, list the nudges due, and propose a new "This week" block for current-focus.md.

## Limits

Agents never submit applications or send messages. They draft; you review and send. Keep it that way even if your agent can drive a browser. An application goes out under your name, so you should be the one who sends it.
