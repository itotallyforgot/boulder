# Industries and packs

A pack tells Boulder how your field talks: which job titles count, what seniority looks like, which tags your bullets use, which interview stories you need. The tool logic is the same for everyone. Only the pack changes.

## The packs that ship

| Pack | Use it for |
|---|---|
| `general` | Anything not listed. A sensible fallback you can tune. |
| `tech` | Software, data, infrastructure, product engineering. |
| `cybersecurity` | Security engineering, operations, architecture, GRC. |
| `accounting-finance` | Accounting, audit, tax, FP&A, controllership. |

Pick one at init (`boulder init ~/job-search --pack accounting-finance`) or change `"pack"` in `boulder.json` later.

## What's in a pack

`packs/<name>.json`:

```json
{
  "name": "accounting-finance",
  "label": "Accounting and finance",
  "domains_core": ["accountant", "controller", "fp&a"],
  "domains_adjacent": ["financial analyst", "revenue operations"],
  "title_veto": ["intern", "bookkeeper"],
  "seniority_ladder": [
    {"level": "entry",  "terms": ["staff", "junior"],      "scope": 0.3},
    {"level": "senior", "terms": ["senior", "sr\\.?"],     "scope": 0.6},
    {"level": "manager","terms": ["manager", "supervisor"],"scope": 0.8},
    {"level": "director","terms": ["director", "controller", "vp"], "scope": 1.0}
  ],
  "theme_tags": ["close", "reporting", "audit", "tax", "systems", "leadership"],
  "story_archetypes": ["Conflict", "Failure", "Tight deadline", "Process improvement"],
  "credentials_note": "Licenses matter here: list them with state and status.",
  "resume_notes": ["Name the ERP. Quantify close days and entity count."],
  "seed_boards": [{"company": "Example Co", "ats": "greenhouse", "slug": "exampleco"}]
}
```

(Illustrative; read the real file for the shipped values.)

- `domains_core` / `domains_adjacent`: title and description words that drive the skill score.
- `title_veto`: titles to drop outright.
- `seniority_ladder`: levels from lowest to highest. `terms` are case-insensitive regex fragments matched against titles with word boundaries added. `scope` feeds the scope score.
- `theme_tags`: the closed list of bullet themes.
- `story_archetypes`: rows of the story coverage matrix in `stories/README.md`.
- `credentials_note`, `resume_notes`: guidance the intake and agents use.
- `seed_boards`: example registry rows.

## Overriding in boulder.json

You don't need a custom pack to tune things. Anything you set under `search` in `boulder.json` wins. Empty lists fall back to the pack:

```json
"search": {
  "domains_core": ["revenue accountant", "technical accounting"],
  "title_veto": ["intern", "tax preparer"],
  "seniority_min": "senior"
}
```

## Tuning your vault's pack

`boulder init` copies the pack you chose to `<vault>/pack.json`, and Boulder reads that copy. Edit it to add title terms, vetoes, theme tags, or archetypes for your own search. Keep its `name` field matching `pack` in `boulder.json`, or Boulder ignores the copy and reads `packs/<name>.json` instead. Switching packs with `boulder interview --apply` copies the new pack in and saves an edited old copy as `pack.json.bak`.

## Writing your own pack

1. Copy `packs/general.json` to `packs/<yourfield>.json` in the Boulder code folder.
2. Set `name` to match the filename.
3. Fill `domains_core` with the words that appear in titles you want. Read 20 real postings first.
4. Build the ladder from real titles in your field, lowest to highest.
5. Write 6 to 10 theme tags that cover what you actually do.
6. List the story archetypes interviewers in your field ask for.
7. `boulder init` or set `"pack"` in `boulder.json`, then `boulder sweep` and see what comes back. Tune.

If you build a good one, consider sending it upstream as a pull request.

## Notes by field

**Tech.** Scope and named systems carry the resume: users, requests per second, uptime, latency, cost. Certifications rarely move a screen. Projects and public work do.

**Cybersecurity.** Be precise about verbs: you operated, built, or advised on a control, and those are different claims. Scope incident metrics carefully. "Mean time to respond" needs a severity band and a time window, and it should never be credited to one tool if a whole process moved it. Coverage claims need a denominator (assets, techniques, business units). Certifications matter more here than in general tech, especially for government work.

**Accounting and finance.** Licenses go first and need the state and status (active, inactive, exam in progress). Quantify close-cycle days, entity count, and audit outcomes (clean opinion, number of findings). Name the ERP. Regulatory filings you prepared or reviewed are strong evidence; say which.

**Other fields.** Start from `general` and tune.

- **Healthcare administration:** patient volume, compliance outcomes (survey results, audit findings), systems (EHR names), budget size.
- **Sales:** quota, attainment percentage, deal size, sales cycle length, territory or segment.
- **Operations:** throughput, cost per unit, error rates, on-time percentage, headcount and sites.

Whatever the field, the rules hold: every number has a source, every scope claim has a denominator, and your bank stays the source of truth.
