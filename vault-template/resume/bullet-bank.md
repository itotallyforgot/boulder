---
tags: [boulder, resume, library]
last_updated: 2026-12-22
---

# Bullet bank

Every real accomplishment, once, with its tags and its proof. Variants pull
from here. Fix facts here, never in a variant.

## Accomplishment keys

One key per real accomplishment, carried by every form of it (bullet, story,
variant line, `claims_map`). Register the key here before you use it. Never
reuse a key for a different accomplishment; retire it with a note instead.

| Key | Accomplishment | Role | Caveats |
|---|---|---|---|
| | | | |

## Tags

Every bullet carries:

- **Theme tags** (one or more): from your industry pack's `theme_tags`. List
  the ones you use here. Don't add a new tag without the user's say-so.
  - Theme tags in use:
- **Exactly one scope band**, derived from the metric's denominator, never
  rounded up. No denominator, no band: ask.
  - `scope-team`: one team or one project you ran.
  - `scope-org`: several teams, a function, or a department.
  - `scope-company`: the whole company, its full product, or all its customers.
  - `scope-industry`: beyond your company: a standard, a regulator, your
    profession, or a market.
- **Track tags** (one or both): `track-people` (the win is enabling others:
  hiring, coaching, promotions, team growth) and `track-ic` (individual
  contributor: the win is the system, process, or result you delivered).
- **`acc:key`**: the accomplishment key from the table above.
- **`unverified`**, inline, on any bullet whose number the user hasn't
  confirmed against a document or system (memory alone doesn't count).
  `boulder claims` fails if `unverified` reaches a variant.

Format (fictional example, accounting pack):

```
## Globex: Accounting Lead (Mar 2021 - Present)
Scope: owns month-end close for 4 US entities; leads 2 staff accountants; reports to the Controller.
- Cut month-end close from 10 business days to 6 (40%) for 4 US entities by rebuilding the close calendar and reconciliation checklist in NetSuite. `acc:close-calendar` `month-end close` `systems and automation` `scope-org` `track-ic` <!-- source: close calendar export -->
- Renegotiated $1.2M in annual vendor spend by building a contract-renewal tracker with procurement. `acc:vendor-renegotiation` `systems and automation` `scope-company` `track-ic` `unverified` <!-- source: Jordan's memory only; needs the savings memo -->

## Initech: Staff Accountant (Jun 2018 - Feb 2021)
Scope: monthly billing reconciliation for 3,000 customer accounts, the full customer base; individual contributor.
- Reconciled billing for 3,000 customer accounts each month, clearing aged variances before quarter close. `acc:billing-recon` `month-end close` `revenue recognition` `scope-company` `track-ic` <!-- source: billing system account report -->
```

The matching key table rows would be:

```
| acc:close-calendar | Close cut from 10 days to 6 (40%), 4 US entities | Globex, Accounting Lead | US entities only |
| acc:vendor-renegotiation | $1.2M annual vendor spend renegotiated | Globex, Accounting Lead | unverified until the savings memo turns up |
| acc:billing-recon | Monthly billing reconciliation, 3,000 accounts | Initech, Staff Accountant | |
```

## Roles

Newest first. `boulder interview --apply` appends a skeleton for each role you
enter; the AI intake (Phase 2) fills it in.

