---
tags: [boulder, honesty]
last_updated: 2026-12-22
---

# Honesty canon

What you may claim, in what words, with what numbers. Read this before writing
anything that leaves the vault. One inflated claim on a resume gets found one
layer deeper, in the interview where you can't back it up.

The machine-checked half lives next to this file:

- `canonical-numbers.txt`: every number you may print, with its source.
- `banned-claims.txt`: phrases that must never appear.
- `watch-claims.txt`: inflation shapes that trigger a question.
- `scoped-claims.txt`: claims that need a qualifier nearby.

`boulder claims <variant>` enforces all four.

## Precedence

1. Vault files. Within the vault, this folder (`honesty/`) and
   `resume/bullet-bank.md` outrank everything else (`stories/`, `strategy.md`,
   application notes).
2. What you tell an agent in the current session.
3. Anything an AI agent remembers, or a chat said earlier.

When two sources disagree, the conflict gets flagged and you decide. It's
never resolved silently. When this folder is wrong, fix it here first, then
regenerate everything downstream. Never patch a variant to cover a canon
error.

## Domain-tenure matrix

The **only** source for "N+ years" claims in a summary, cover letter, or form
answer. The job description picks which real domains to put first; it never
sets the span and never adds a domain.

- A **tenure** claim ("8+ years in financial reporting") needs a row here that
  says OK.
- A **trajectory** claim ("from staff accountant to controller") describes a
  path and carries no years. Use it when tenure doesn't support a span.

| Domain | Real tenure | Provenance | "N+ years" OK? |
|---|---|---|---|
| _Example: Accounting_ | _7+ yrs_ | _Initech Jun 2018 to Feb 2021, Globex Mar 2021 to now_ | _YES as "7+ years"_ |
| _Example: People management_ | _Globex only_ | _leads 2 staff accountants at Globex_ | _NO span; say "lead 2 staff accountants"_ |
| | | | |

Rules:

- Count only time actually spent doing the thing, not time at a company that
  did the thing.
- Overlapping roles don't add up. Two jobs held at once count once.
- Round down. "Almost 8 years" is "7+ years".

## Employer cards

One card per employer, newest first. Copy the block below.

### Employer: <Company> (<start> to <end>)

- **True scope:** title(s), team size, reporting line, budget, what you owned
  and what you only contributed to.
- **Do-not-claim:** things that sound true but aren't. Examples: "built" when
  you extended; a team you worked beside but didn't lead; a launch that
  happened after you left.
- **Approved phrasings:** exact wording you've decided is accurate for tricky
  claims. Reuse it verbatim.
- **Redactions:** codenames, client names, unreleased products, anything under
  NDA. Give the public-safe substitute.
- **Gates:** conditions on use. Example: "The 40% figure only with 'US
  entities' next to it" (also add it to `scoped-claims.txt`).

#### Example card (fictional, delete it)

### Employer: Globex (Mar 2021 to present)

- **True scope:** Accounting Lead, Remote. Owns month-end close for 4 US
  entities. Leads 2 staff accountants. Reports to the Controller. No budget
  authority.
- **Do-not-claim:** "built the close process" (it existed; Jordan rebuilt the
  calendar and checklist). "Implemented NetSuite" (it was already live; Jordan
  rebuilt the close inside it).
- **Approved phrasings:** "rebuilt the close calendar and reconciliation
  checklist in NetSuite".
- **Redactions:** the close rebuild's internal codename. Say "a close calendar
  rebuild".
- **Gates:** the 40% close-time cut (10 days to 6) is US entities only. The
  $1.2M vendor figure stays out until Jordan has the savings memo.

## Cross-cutting rules

- **Ownership verbs are different claims.** Operated, built, supported, led,
  advised, approved. Pick the one that's true. Advised is not led; supported
  is not built.
- **NDA and codenames.** Never print an internal codename, unreleased product,
  or confidential client name. Record the substitute on the employer card and
  ban the codename in `banned-claims.txt`.
- **Deliberate understatements.** Some numbers are lower than the truth on
  purpose (a conservative count you can defend in any room). List them here so
  nobody "corrects" them upward.
  - _Example: Initech billing accounts published as "3,000" though the
    account report shows a few more; 3,000 is what Jordan can source._
- **Employment gaps.** One honest line, no apology: caregiving, study, health
  (you never have to say which), a planned break, a layoff. Record the
  approved wording here and reuse it.
- **Current employer.** Material from your current job is quarantined: no
  confidential numbers, no internal documents in your portfolio, nothing that
  breaks your employment agreement. Describe scope and outcomes in public-safe
  terms only.
- **Licenses and credentials.** Claim only what's active, with the issuing body
  and (where it applies) the state or country. "In progress" or "passed 2 of 4
  sections" must say so. Record each one in the Credentials table below.
- **Other people's work.** Credit tools, systems, and ideas you extended but
  didn't originate. "Extended", "adopted", and "scaled" are honest verbs.

## Credentials

Education, licenses, and certifications, exactly as they may be printed. For
licenses, list the issuing body, the state or country, and the status.

| Credential | Issuer, state or country | Status | Proof |
|---|---|---|---|
| _Example: BS Accounting_ | _State University_ | _Completed 2018_ | _diploma_ |
| _Example: CPA_ | _state board of accountancy_ | _CPA-eligible, not licensed; never write "CPA" alone_ | _eligibility letter_ |
| | | | |

## How a variant builder uses this

1. Read the employer card before writing that employer's bullets.
2. Take numbers only from `canonical-numbers.txt`.
3. Take years claims only from the domain-tenure matrix.
4. Run `boulder claims <variant>` and fix failures here or in the bullet bank,
   never in the variant alone.
