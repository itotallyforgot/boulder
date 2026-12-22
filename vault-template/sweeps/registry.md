---
tags: [boulder, sweeps]
last_updated: 2026-12-22
---

# Sweep registry

| Company | ATS | Slug | Tier | Notes |
|---|---|---|---|---|

## Usage

Companies whose public job boards `boulder sweep` checks. Add rows with
`boulder probe "Company Name" --append`, which guesses the applicant
tracking system (ATS) and slug and writes the row. Probe first without `--append` if you want to see the guess.

- **ATS:** `greenhouse`, `lever`, `ashby`, `workday`, or `smartrecruiters`.
- **Slug:** the board's ID from its URL. Workday uses `tenant/wdN/site` with a
  literal `wd` before the number (`acme/wd5/External`). Greenhouse boards on
  the EU host are written `eu:<slug>`; probe writes that form for you.
  `TBD` (not found yet) and `DEAD` (board gone) rows are skipped.
- **Tier:** `A`, `B`, or `C`, matching `targets.md`.
- Companies on other systems (iCIMS, Taleo, SuccessFactors, Big 4 career
  sites): list them in `targets.md` under "Companies to research", check them
  by hand weekly or through their job alerts, and paste posting URLs into
  `boulder new-app` or `boulder verify`.
