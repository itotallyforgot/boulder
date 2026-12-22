# Boulder

> One must imagine the job seeker happy.

Boulder is a job search you run like a system. It's two things: a folder of
plain Markdown you own (your vault), and a small command-line tool that works
on it. The tool sweeps company job boards and scores roles against your own
rubric. It tracks every application, checks your resume for claims you can't
back up, renders it to PDF, and turns recorded interviews into transcripts you
can debrief from.

It started as one person's private setup for a senior job search. This is the
public version, rebuilt to work for any field. Packs ship for software and
tech, cybersecurity, and accounting and finance, plus a general pack you can
point at anything else.

The name comes from Camus and the myth of Sisyphus. A job search is the same
climb every day. Boulder writes each day's work into files you keep, so you
start tomorrow where you stopped today.

## What's in the box

| Piece | What it does |
|---|---|
| **Intake interview** | A guided interview (AI-led or plain CLI) that mines your history for scope, numbers, and stories, and writes them into the vault. This is where most of the value comes from. |
| **Honesty canon** | One source of truth for every number and claim you're allowed to make. `boulder claims` fails a resume that invents a metric, inflates a span, or leaks an unverified figure. |
| **Bullet bank and variants** | Every accomplishment lives once, tagged and keyed. Each job gets its own resume variant composed from the bank, never from another variant. |
| **Sourcing sweep** | Queries public Greenhouse, Lever, Ashby, Workday, and SmartRecruiters boards for your target companies, filters and scores the results, and reports near misses so nothing hides. |
| **Pipeline and tracker** | Two Markdown tables: what you found and what's in flight. Follow-up dates, aging, and lint so the tables stay honest. |
| **Interview capture** | Prep and debrief templates, a two-channel recording recipe, Whisper transcription, and a speaker-labeled transcript merge. |
| **Weekly review** | One command generates the agenda: overdue follow-ups, stale rows, missing debriefs, drift between tables. |

## Quick start

You need Python 3.9 or newer. Nothing else is required to get going.

```bash
git clone https://github.com/itotallyforgot/boulder.git
cd boulder
```

No git? [Download the ZIP](https://github.com/itotallyforgot/boulder/archive/refs/heads/main.zip)
and unzip it. The folder is named `boulder-main`, so `cd boulder-main` instead.

Create a vault, point the tool at it, and run the intake. macOS or Linux:

```bash
python3 boulder.py init ~/job-search --pack tech
export BOULDER_VAULT=~/job-search
python3 boulder.py interview
python3 boulder.py doctor
```

Windows PowerShell (use `python` instead of `py -3` if `py` isn't found):

```powershell
py -3 boulder.py init "$HOME\job-search" --pack tech
$env:BOULDER_VAULT = "$HOME\job-search"
py -3 boulder.py interview
py -3 boulder.py doctor
```

Packs: `general`, `tech`, `cybersecurity`, `accounting-finance`. The
`export` and `$env:` lines last only until you close the terminal. `init`
prints the lines that make the setting and a `boulder` shortcut permanent;
[getting-started step 4](docs/getting-started.md#4-make-the-command-short)
explains where they go.

Open `~/job-search` in [Obsidian](https://obsidian.md) (free to use) or any
text editor. Full walkthrough: [docs/getting-started.md](docs/getting-started.md).

### With an AI agent (recommended)

The CLI interview covers the basics. The rest of the intake turns "I ran the
close process" into a bullet with a denominator and a source, and that part
works best with an agent. Open your vault in Claude Code, Codex, Cursor, or a ChatGPT or Claude
project with the files attached, and say:

```text
Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md. Resume from interview/progress.md.
```

The vault ships `AGENTS.md` and `CLAUDE.md`, so the agent knows the rules
before it writes a word: numbers come from the canon, unconfirmed figures get
marked `unverified`, and it never submits an application or sends a message
for you. See [docs/ai-agents.md](docs/ai-agents.md).

## The loop

```text
sweep -> triage pipeline -> new-app -> compose variant -> claims -> render
      -> you apply -> track -> prep -> record -> transcribe -> debrief -> weekly
```

| Command | Does |
|---|---|
| `boulder sweep --write --append` | Sweep your registry, score roles, log the report, add passing roles to the pipeline |
| `boulder track --pipeline "Acme Corp" --role "Senior" --status Apply` | Triage a pipeline row (`Apply`, `Pass`, `Watch`, `Hold`, `Reviewing`) |
| `boulder probe "Acme Corp" --append` | Find a company's job board and add it to your registry (drop `--append` to just see the guess) |
| `boulder verify <url>` | Is this posting still live? |
| `boulder new-app <slug> --url <url>` | Folder with a JD snapshot, fit vet, and correspondence log |
| `boulder claims <variant>` | Honesty lint against your canon |
| `boulder render <variant>` | Resume to HTML and PDF, with applicant tracking system (ATS) parse checks |
| `boulder track --new "Acme Corp" --role "Senior Accountant"` | Add or update tracker rows (the only sanctioned writer) |
| `boulder lint` / `boulder reconcile` | Keep the tables consistent |
| `boulder transcript merge them.srt me.srt -o out.md` | Speaker-labeled transcript |
| `boulder weekly --write` | This week's review agenda |

The table writes `boulder` for short. Set it up with the lines `init` prints
(macOS and Linux: `alias boulder="python3 /path/to/boulder/boulder.py"`;
Windows: `function boulder { py -3 "C:\path\to\boulder\boulder.py" @args }`).

## Optional tools

Each is detected at runtime. Missing ones are skipped with a message, never a crash.

- **Chrome, Edge, Chromium, or Brave** renders PDFs. Without one you get HTML to print.
- **poppler** (`pdftotext`, `pdfinfo`) adds page-count and ATS parse checks.
- **ffmpeg and whisper.cpp** transcribe recorded interviews.
- **git** if you want history on your vault (keep that repo private).

## Privacy

Your vault holds your comp history, work authorization, and transcripts of
other people talking. Keep it private. Never push it to a public repo. The tool
has no telemetry, stores no credentials, and doesn't scrape sites that need a
login (no LinkedIn, Indeed, or Glassdoor scraping). Use their email alerts and
paste the links. More in [docs/privacy.md](docs/privacy.md).

Recording an interview without consent is illegal in many places. Read the
consent section of [docs/interviews.md](docs/interviews.md) before you record
anything.

## Docs

- [Getting started](docs/getting-started.md)
- [Setting up your vault](docs/vault-setup.md) (Obsidian and alternatives)
- [The workflow](docs/workflow.md)
- [Sourcing and scoring](docs/sourcing.md)
- [Resumes and variants](docs/resume.md)
- [The honesty canon](docs/honesty.md)
- [Interviews, recording, transcription](docs/interviews.md)
- [Working with AI agents](docs/ai-agents.md)
- [Industry packs](docs/industries.md)
- [Email](docs/email.md)
- [Privacy](docs/privacy.md)
- [Architecture](docs/ARCHITECTURE.md)

## Contributing

Issues and pull requests are welcome, especially new industry packs. Run the
tests first:

```bash
python3 -m unittest discover -s tests
```

## License

MIT. See [LICENSE](LICENSE).
