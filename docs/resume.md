# Resumes

Boulder keeps a library of your accomplishments, and you build a short, targeted resume variant from it for each job. The full rules live in your vault at `resume/STANDARDS.md`. This page explains the model.

## The data model

```
resume/master-resume.md     everything, in resume form, one per career
resume/bullet-bank.md       every accomplishment bullet, tagged
stories/star-bank.md        the same accomplishments as interview stories
honesty/                    what you may and may not claim
        |
        v
resume/variants/<slug>.md   one per job description
        |
        v
resume/exports/             HTML and PDF
```

The bank is the source. Variants are disposable. If a variant has a mistake, fix the bank or the canon and rebuild the variant.

## Accomplishment keys

Each real accomplishment gets one key, written `acc:kebab-key`, for example `acc:close-calendar` or `acc:billing-recon`. The key travels with every form of that accomplishment: the bullet, the story, the line in a variant. The registry table at the top of `bullet-bank.md` lists them:

```
| Key | Accomplishment | Role | Caveats |
|---|---|---|---|
| acc:close-calendar | Close cut from 10 days to 6 (40%), 4 US entities | Globex, Accounting Lead | US entities only; 6 days is the median of the last 4 closes |
```

Never reuse a key for a different accomplishment. A variant's `claims_map` frontmatter records which keys each company section draws on, so you can trace every line back to the bank.

## Tags

Every bullet in the bank carries:

- **Theme tags** from your pack's closed list (see `theme_tags` in your vault's `pack.json`, a copy of the pack you chose at `init`). Compose pulls bullets by theme. An AI agent must ask you before inventing a new tag.
- **Exactly one scope band:** `scope-team`, `scope-org`, `scope-company`, or `scope-industry` (beyond your company: a standard, a regulator, your profession, or a market). The band comes from the metric's denominator. "Cut close time for my team of 4" is `scope-team` even if it felt bigger. Never round up.
- **Track tags:** `track-people` (you grew or led people) and/or `track-ic` (individual contributor: you built or fixed the thing yourself).
- **`unverified`** inline on any number you haven't confirmed against a document or system. `boulder claims` fails if `unverified` reaches a variant.

Example bullet:

```
- Cut month-end close from 10 business days to 6 (40%) for 4 US entities by rebuilding the close calendar and reconciliation checklist in NetSuite `acc:close-calendar` `month-end close` `systems and automation` `scope-org` `track-ic`
```

## Compose procedure (short form)

The full steps are in `resume/STANDARDS.md`. In brief:

1. Read the job description. List every ask.
2. Copy `resume/variants/_TEMPLATE.md` to `resume/variants/<company>-<role>.md`. Fill the frontmatter: `target_company`, `target_role`, `jd_url`, `track` (`ic` or `management`).
3. Pull bullets from the bank by theme tag. Widest honest scope first.
4. Write the summary per the Professional Summary standard.
5. Run the **JD-coverage pass**: mark every ask ANSWERED, THIN, or ABSENT. ABSENT gets evidence from the bank or an honest-gap note. Every line you add is paid for by a named cut, because page space is fixed.
6. `boulder claims` until it passes.
7. `boulder render`.
8. Deliver two things: the job posting link and the PDF path.

## Standards summary

- **Summary:** level, years, and domain first; then scope; then two or three named outcomes with numbers; then what sets you apart. No adjective soup, no years-span inflation, no verb stronger than the claim. Years claims come only from the domain-tenure matrix in `honesty/canon.md`.
- **Numbers:** every number in a variant needs a row in `honesty/canonical-numbers.txt`, small counts included ("4 entities", "2 staff"). Only years from 1970 to 2100 are exempt, unless you raise `honesty.exempt_small_ints` in `boulder.json`.
- **Bullets (XYZ):** outcome, measure, method. Every bullet has a number or a named system. Banned openers: "Participated in", "Helped", "Responsible for", "Familiar with". Ownership verbs are different claims: operated, built, supported, led, advised, approved. Pick the true one.
- **Scope calibration:** your lead bullets show a denominator at the level you're targeting. Move true scope words forward. Never invent them.
- **Section rebuild gate:** when a section isn't working, reread the standard, read two to four variants that got responses, name the gaps, map them to the job description, rebuild from canon, verify.
- **Two tracks, two documents:** an individual-contributor resume and a management resume are separate. Never a hybrid.
- **Never include:** objective statement, "references available" line, street address, photo, GPA (unless you're early career), skill bars.

## The variant format

```
---
target_company: Acme Corp
target_role: Senior Accountant
jd_url: https://...
status: draft
track: ic
claims_map: {}
notes: ""
---
## Summary
## Experience
### Globex
**Accounting Lead** | Remote | Mar 2021 - Present
- bullet
## Projects
## Skills
## Education
```

Your name and contact block come from `boulder.json`, never from the variant. `status` moves `draft` to `rendered` to `sent`, then `frozen` once you've applied so it's a record of what they saw.

## Rendering

`boulder render` turns a variant into HTML, then into a PDF using a headless browser. It looks for Google Chrome, Microsoft Edge, or Chromium. Without one, it writes the HTML and tells you to open it and print to PDF from any browser (File, Print, Save as PDF, margins default). `boulder doctor` reports whether a browser was found.

Page count comes from `resume.pages` in `boulder.json`; accent color from `resume.accent`.
