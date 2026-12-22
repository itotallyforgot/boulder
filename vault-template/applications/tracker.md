---
tags: [boulder, applications, tracker]
last_updated: 2026-12-22
---

# Tracker

| Company | Role | Status | Source | Referral | Owner | Next action | Next check | Last touch |
|---|---|---|---|---|---|---|---|---|

## How this table works

Every application you've submitted, from `Applied` to a final outcome. Only
`boulder track` writes rows; `boulder lint` checks them.

- **Status** cell is `Token\| free text`. Tokens: `Applied`, `Screen`,
  `Interviewing`, `Final`, `Offer`, `Accepted`, `Rejected`, `Withdrawn`,
  `Ghosted`. The last four are terminal.
- **Next check** holds an ISO date (YYYY-MM-DD) on open rows and `-` on
  terminal rows.
- **Cadence:** nudge on day 7 and day 14 after the last touch with no reply
  (templates in `networking/outreach-templates.md`). At day 30 with no reply,
  mark it `Ghosted`. A ghosted row can reopen if they come back.
- Log every message you send and receive in the application's
  `applications/<slug>/correspondence-log.md`.
