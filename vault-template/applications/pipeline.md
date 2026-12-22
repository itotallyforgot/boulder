---
tags: [boulder, applications, pipeline]
last_updated: 2026-12-22
---

# Pipeline

| Company | Role | Channel | Fit | Comp | Mode | Notes | Status | Next action | Sourced |
|---|---|---|---|---|---|---|---|---|---|

## How this table works

Roles you've found but haven't applied to. `boulder sweep --write --append`
adds rows; `boulder track --pipeline` changes them, for example
`boulder track --pipeline "Acme Corp" --role "Senior" --status Apply`. Don't
hand-edit rows.

- **Role** is `[title](url)`. **Fit** is `NN (Sk C M Sc T)`: the total score,
  then skill, comp, mode, scope, and tier sub-scores.
- **Status:** `Sourced` (new), `Reviewing` (reading the JD), `Watch` (not now,
  maybe later), `Hold` (waiting on something), `Apply` (tailor a variant),
  `Pass` (no), `Closed` (posting gone).
- Triage every new row within a few days. `Apply` rows move to
  `applications/tracker.md` once you've submitted.
- Before applying, run `boulder verify <url>` so you don't tailor a resume for
  a dead posting.
