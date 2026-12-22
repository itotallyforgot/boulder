# Architecture

How Boulder is put together, for contributors and for anyone who wants to bend it.

## Two halves

1. **The vault.** A folder of plain Markdown you own. `boulder init` copies
   `vault-template/` into it. Obsidian is the suggested editor, but any text
   editor works. All state lives here: strategy, honesty canon, bullet bank,
   stories, pipeline, tracker, interview notes.
2. **The tool.** `boulder.py` plus the `boulder/` Python package. Python 3.9+,
   standard library only. Every command reads and writes the vault; the tool
   holds no state of its own.

An AI agent (Claude Code, Codex, Cursor, ChatGPT with files, anything that can
read a folder) is the third, optional, piece. The vault ships `AGENTS.md` and
`CLAUDE.md` so an agent knows the rules the moment it opens the folder.

## Repo layout

```
boulder.py                 entry point: python3 boulder.py <command>
boulder/
  __init__.py              __version__
  cli.py                   argparse wiring; each module exposes add_parser(sub) and run(args)
  config.py                load/save <vault>/boulder.json; find_vault(); pack loading
  init.py                  `init`  : copy vault-template/, write boulder.json and pack.json, git-init optional
  doctor.py                `doctor`: check python, optional deps, vault health
  interview.py             `interview`: resumable CLI intake (no AI needed)
  ats.py                   board fetchers (greenhouse, lever, ashby, workday, smartrecruiters)
  score.py                 gates + weighted fit score, all driven by config + pack
  sweep.py                 `sweep` : registry -> fetch -> filter -> dedupe -> score -> report
  probe.py                 `probe` : guess a company's ATS + slug, print a registry row
  verify.py                `verify`: is this posting still live?
  tracker.py               `track` (edit), `lint`, `reconcile`
  apps.py                  `new-app`: per-application folder
  weekly.py                `weekly`: weekly review agenda
  claims.py                `claims`: honesty lint for a resume variant
  render.py                `render`: variant markdown -> HTML -> PDF (headless Chrome/Edge/Chromium if found)
  transcript.py            `transcript merge`: two-channel SRT -> labeled markdown
packs/                     industry packs (JSON): general, tech, cybersecurity, accounting-finance
vault-template/            what `init` copies
interview/INTAKE.md        the AI-led intake protocol (also copied into the vault)
scripts/transcribe.sh      ffmpeg channel split + whisper.cpp
tests/                     unittest, offline (fixtures, no network)
docs/                      guides
```

## Vault layout (what `init` creates)

```
<vault>/
  START-HERE.md            first file a human opens
  AGENTS.md / CLAUDE.md    rules for AI agents
  boulder.json             config (written by init + interview)
  pack.json                your copy of the industry pack (written by init; edit freely)
  current-focus.md         this-week block, 7-day freshness rule
  strategy.md              goal, positioning, constraints, floors
  targets.md               target roles, target companies, exclude list
  interview/
    INTAKE.md              AI intake protocol
    progress.md            intake checklist (resumable)
    answers.json           CLI interview answers
  honesty/
    canon.md               domain-tenure matrix, per-employer cards, rules
    canonical-numbers.txt  every number you may print, with its source
    banned-claims.txt      regexes that must never appear
    watch-claims.txt       inflation shapes that trigger a warning
  resume/
    master-resume.md
    bullet-bank.md
    variants/_TEMPLATE.md
    exports/               rendered output (gitignored in the vault)
  stories/
    README.md              coverage matrix + story format
    star-bank.md
    answer-bank.md
  applications/
    pipeline.md            sourcing funnel (Sourced -> Apply)
    tracker.md             in-flight truth (Applied -> Offer)
    form-answers.md        canonical answers to application form fields
    <slug>/                one folder per application (new-app)
  sweeps/
    registry.md            company boards to sweep
    logs/                  dated sweep reports
  interview-prep/TEMPLATE-round-prep.md, TEMPLATE-debrief.md
  networking/people.md, conversation-log.md, outreach-templates.md
  weekly-reviews/
```

## Config: `<vault>/boulder.json`

```json
{
  "version": 1,
  "name": "Jordan Example",
  "pack": "tech",
  "headline": "Senior Software Engineer",
  "contact": {"email": "", "phone": "", "location": "", "links": []},
  "search": {
    "domains_core": [],          "domains_adjacent": [],
    "title_veto": [],            "seniority_min": "senior",
    "remote": "remote-first",    "locations_ok": [],
    "countries_ok": ["US"],      "comp_floor_base": 0,
    "comp_currency": "USD",      "exclude_companies": [],
    "tier_a_companies": [],      "threshold": 55,
    "max_results": 25
  },
  "weights": {"skill": 30, "comp": 25, "mode": 20, "scope": 15, "tier": 10},
  "resume": {"pages": 2, "accent": "#1f4e79"},
  "tracker": {"nudge_days": [7, 14], "ghost_days": 30},
  "honesty": {"exempt_small_ints": 0},
  "tool": "/path/to/boulder/boulder.py"
}
```

Empty lists in `search` fall back to the pack. User values always win.

`tool` is the absolute path to `boulder.py`, written by `init`. If you move the
Boulder folder, edit it; `doctor` warns when it points nowhere.

`honesty.exempt_small_ints`: `claims` lets integers up to this value through
without a row in `canonical-numbers.txt`. The default, 0, exempts nothing, so
counts like 4 entities or 10 days need a canonical row. Years 1970-2100 are
always exempt.

## Pack: `packs/<name>.json` and `<vault>/pack.json`

`init` copies `packs/<pack>.json` to `<vault>/pack.json`, so the vault owns its
pack and you can tune it. `config.load()` uses `<vault>/pack.json` when it
exists and its `"name"` equals `boulder.json`'s `"pack"`; otherwise it falls
back to the repo's `packs/<name>.json`. When `interview --apply` changes the
pack, the new repo pack is copied in, and an edited old copy (one that differs
from its repo original) is kept as `pack.json.bak`. `doctor` shows which file
is in use.

```json
{
  "name": "tech",
  "label": "Software and tech",
  "domains_core": ["software engineer", "backend", "platform"],
  "domains_adjacent": ["devops", "data engineer"],
  "title_veto": ["intern", "sales engineer"],
  "seniority_ladder": [
    {"level": "entry",     "terms": ["junior", "associate", "i\\b"],        "scope": 0.3},
    {"level": "mid",       "terms": ["ii\\b", "engineer"],                  "scope": 0.4},
    {"level": "senior",    "terms": ["senior", "sr\\.?"],                   "scope": 0.6},
    {"level": "staff",     "terms": ["staff", "lead", "manager"],          "scope": 0.8},
    {"level": "principal", "terms": ["principal", "director", "head of", "vp"], "scope": 1.0}
  ],
  "theme_tags": ["backend", "infra", "data", "reliability", "leadership", "product"],
  "story_archetypes": ["Conflict", "Failure", "Influence without authority", "..."],
  "credentials_note": "Certifications rarely move tech screens; projects and scope do.",
  "resume_notes": ["One page under ~8 years experience, two pages above."],
  "seed_boards": [{"company": "Example Co", "ats": "greenhouse", "slug": "example"}]
}
```

Terms are case-insensitive regex fragments matched against job titles with word
boundaries added by `score.py`.

## Data contracts

**Pipeline row** (`applications/pipeline.md`, 10 columns):
`| Company | Role | Channel | Fit | Comp | Mode | Notes | Status | Next action | Sourced |`
Role is `[title](url)`. Fit is `NN (Sk C M Sc T)`. Status tokens:
`Sourced, Reviewing, Watch, Hold, Apply, Pass, Closed`.

**Tracker row** (`applications/tracker.md`, 9 columns):
`| Company | Role | Status | Source | Referral | Owner | Next action | Next check | Last touch |`
Status cell = `Token\| free text`. Tokens:
`Applied, Screen, Interviewing, Final, Offer, Accepted, Rejected, Withdrawn, Ghosted`.
Terminal: `Accepted, Rejected, Withdrawn, Ghosted`. Open rows carry an ISO date in
Next check; terminal rows carry `-`. Only `boulder track` writes rows. Column
lookups are by header name, never by position, and parsing honors the `\|` escape.

**Registry row** (`sweeps/registry.md`, 5 columns):
`| Company | ATS | Slug | Tier | Notes |`
ATS in `greenhouse, lever, ashby, workday, smartrecruiters`. Workday slug is
`tenant/wdN/site` (tenant and site: letters, digits, `_`, `-`). A Greenhouse
board on the EU host (`job-boards.eu.greenhouse.io`) is written `eu:<slug>`.
Slug `TBD` or `DEAD` is skipped.

**Honesty files:** fields separated by a tab (or a run of 2+ spaces, for
editors that expand tabs), `#` comments. A row with too few fields is a
`FORMAT` gate failure, never silently ignored.
- `canonical-numbers.txt`: `token<TAB>context<TAB>source`
- `banned-claims.txt`: `regex<TAB>reason`
- `watch-claims.txt`: `regex<TAB>question to answer`
- `scoped-claims.txt`: `claim regex<TAB>qualifier regex[<TAB>window chars]`

**Variant** (`resume/variants/<slug>.md`): frontmatter (`target_company`,
`target_role`, `jd_url`, `status: draft|rendered|sent|frozen`, `track: ic|management`,
`claims_map`, `notes`), body with `## Summary`, `## Experience` (H3 company,
then `**Title** | Location | Dates`, then bullets), optional `## Projects`,
`## Skills`, `## Education`.

## Rules every module follows

- Standard library only. Optional external tools (headless browser, pdftotext,
  ffmpeg, whisper.cpp) are detected at runtime and skipped with a clear message.
- Network failures never look like an empty result. A sweep that fetches zero
  postings exits non-zero. "Unknown" is never treated as "closed".
- Writers refuse to produce malformed rows; every write runs the matching lint.
- Exit codes: 0 ok, 1 gate failure, 2 usage error, 3 network/empty.
- No telemetry, no credentials, no scraping of sites that require sign-in.
