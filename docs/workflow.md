# Workflow

Boulder is a loop. You run the daily part in about 20 minutes and the weekly part in about an hour. The tool never submits applications or sends messages. You do.

## The pipeline

```
LIBRARY   master resume, bullet bank, stories, honesty canon
   |
PROSPECT  sweep -> applications/pipeline.md
   |
COMPOSE   one resume variant per job description
   |
RENDER    variant -> HTML -> PDF
   |
TRACK     applications/tracker.md, prep, debrief, weekly review
```

One rule runs through all of it: never fix a downstream file to cover an upstream error. If a variant has a wrong number, fix it in `resume/bullet-bank.md` or `honesty/canonical-numbers.txt`, then regenerate the variant.

## Daily loop

1. **Sweep.** `boulder sweep --write --append` fetches the boards in `sweeps/registry.md` and scores new postings. `--write` saves a dated report to `sweeps/logs/`; `--append` adds passing roles to `applications/pipeline.md` with status `Sourced`. Schedule it (see [sourcing.md](sourcing.md)) so it's waiting for you.
2. **Triage the pipeline.** For each `Sourced` row in `applications/pipeline.md`, read the posting, then set a status with the tool: `boulder track --pipeline "Acme Corp" --role "Senior" --status Apply` (or `Reviewing`, `Watch`, `Hold`, `Pass`). `--role` takes the start of the role title. Don't edit the rows by hand. Before you apply, confirm the posting is still live: `boulder verify <url>`.
3. **Start the application.** For each `Apply` row: `boulder new-app` creates `applications/<slug>/`, the per-application folder that holds the job description, prep docs, and a correspondence log. Run `boulder new-app --help` for its arguments.
4. **Compose a variant.** Copy `resume/variants/_TEMPLATE.md` to `resume/variants/<slug>.md` and build it from the bullet bank, following `resume/STANDARDS.md` (compose procedure and JD-coverage pass). An AI agent does this well; see [ai-agents.md](ai-agents.md).
5. **Claims check.** `boulder claims` on your variant (`boulder claims --help` shows how to name it). It fails on banned claims, numbers not in your canon, and any leftover `unverified` tag. It warns on inflation shapes. Fix the bank, not the variant, then rerun.
6. **Render.** `boulder render` on the same variant writes HTML and, if Chrome, Edge, or Chromium is installed, a PDF to `resume/exports/`.
7. **Apply.** You submit the application yourself, using `applications/form-answers.md` for the form fields.
8. **Track.** Add the row with `boulder track` (`boulder track --help` lists the arguments). Only `boulder track` writes tracker rows, so the table stays parseable. Log every message you send in the application's `correspondence-log.md`.

## When an interview lands

1. **Prep.** Copy `interview-prep/TEMPLATE-round-prep.md` into `applications/<slug>/` and fill it. The GUARDRAILS section lists every claim you may make and where it's sourced.
2. **Record (with consent) and transcribe.** See [interviews.md](interviews.md). `scripts/transcribe.sh <stereo-audio-file>` transcribes each channel and merges them into a speaker-labeled `transcript.md` in a `<name>-transcript/` folder next to the recording. Copy `transcript.md` (not the audio) into `applications/<slug>/transcripts/`.
3. **Debrief within 24 hours.** Copy `interview-prep/TEMPLATE-debrief.md` and fill it while it's fresh.
4. **Propagate.** Every fact you stated in the room goes in the debrief's facts table. If you said something the canon doesn't have, either add it to the canon (with a source) or note that you overstated and correct course next round.
5. **Update the tracker.** `boulder track` with the new status and next check date.

## Weekly loop

1. `boulder lint` and `boulder reconcile` catch malformed rows and drift between the pipeline and the tracker.
2. `boulder weekly` prints your review agenda, including tracker rows due for a nudge (day 7 and 14 after last touch) and rows that have hit the `Ghosted` line (day 30).
3. Write the review in `weekly-reviews/YYYY-MM-DD.md`. The prompts are in `weekly-reviews/README.md`.
4. Replace the `## This week (YYYY-MM-DD)` block in `current-focus.md`. If that date is more than seven days old, the block is stale and agents will tell you so.
5. Commit or sync your vault.

## Cadence numbers

- Nudge at day 7 and day 14 after last touch. Mark `Ghosted` at day 30. Change these in `boulder.json` under `tracker`.
- Debrief within 24 hours of every round.
- Refresh `current-focus.md` at least weekly.
