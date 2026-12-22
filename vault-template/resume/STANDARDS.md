---
tags: [boulder, resume, standards]
last_updated: 2026-12-22
---

# Resume standards

The rules every variant meets. `boulder claims` checks the honesty half by
machine. The rest is on you (or your agent), checked against this page.

## Data model

- **Library:** `master-resume.md` and `bullet-bank.md` hold every accomplishment
  once. `honesty/` says what may be claimed.
- **Variant:** `variants/<company>-<role>.md`, one per job, cut from the library.
- **Export:** `boulder render` writes the PDF into `exports/`.
- **Never fix downstream.** A wrong number in a variant is fixed in the bullet
  bank and `honesty/canonical-numbers.txt`, then the variant is regenerated.

## Professional Summary standard

**Purpose:** in about 10 seconds, tell the reader your level, your domain, the
size of what you've owned, and why you rather than the next person.

**Length by level:**

| Level | Length |
|---|---|
| Entry or early career | 2 sentences, or skip it and lead with education and projects |
| Mid | 2 to 3 sentences |
| Senior and above | 3 to 4 sentences, under about 70 words |

**Order:**

1. Level, years, and domain. Years only from the domain-tenure matrix in
   `honesty/canon.md`.
2. Scope: the widest true denominator (team size, entities, budget, users,
   customers, revenue).
3. Two or three named outcomes with numbers from `canonical-numbers.txt`.
4. Differentiator: the one thing that sets you apart for this role.

**Banned in a summary:**

- Adjective soup: "results-driven", "dynamic", "passionate", "detail-oriented".
- Buzzwords with no referent: "synergy", "thought leader", "end-to-end"
  without saying what the ends are.
- Years-span inflation: a span the tenure matrix doesn't support, or a span
  borrowed from the JD's wording.
- Verbs stronger than the claim: "led" when you supported, "built" when you
  extended, "owned" when you contributed.

**Check before you keep it:** every number is canon (small counts too, like
"4 entities": only years are exempt unless you raised
`honesty.exempt_small_ints` in `boulder.json`); the years claim has a matrix
row; a stranger could name your level and domain after one read.

## Bullet standard (XYZ)

**Shape:** outcome + measure + method. "Accomplished X, measured by Y, by
doing Z."

- Every bullet carries a number or a named system. No number and no named
  system means the bullet is a duty, not an accomplishment: dig for the result
  or cut it.
- **Banned openers:** Participated in, Helped, Responsible for, Familiar with,
  Worked on, Assisted with.
- **Ownership verb ladder.** These are different claims, not synonyms:
  - *operated*: ran something that already existed
  - *built*: created it
  - *supported*: someone else owned it; you contributed
  - *led*: you directed the work and the people doing it
  - *advised*: you recommended; others decided and did
  - *approved*: you held the sign-off

  Use the verb the employer card in `honesty/canon.md` supports.
- **So-what pass:** read each bullet and ask "so what?" If the answer isn't in
  the bullet, add it or cut the bullet.
- One line, two at most. Past tense for past roles, present for the current one.

## Scope-calibration gate

Screeners read your level off the denominators in your first bullets before
they compare anything else. A senior role with team-sized lead bullets reads
as a mid-level candidate.

- The first two bullets under each recent role show a denominator at the
  target level (entities, teams, customers, budget, users).
- Order bullets widest scope first: `scope-company` and `scope-industry`
  before `scope-org` before `scope-team`.
- **Move true scope words forward; never invent scope.** If the denominator is
  real but buried at the end of the bullet, bring it to the front. If it isn't
  real, the bullet stays where it is.
- If no bullet supports the target level, rewording won't fix it. The target
  is too high for the evidence you have. Say so.

## IC and management tracks

IC means individual contributor. Two documents, never a hybrid.

- **IC track (`track: ic`):** lead with systems, processes, and results you
  delivered. Pull `track-ic` bullets first.
- **Management track (`track: management`):** each role gets a scope line
  (headcount, budget, teams), and lead bullets are about people and
  organizations (`track-people`). People scope comes only from roles where you
  actually had it.
- Pick the track from the JD. If you're unsure, write both and compare.

## Never include

- Objective statement
- "References available upon request"
- Street address (city and state, or "Remote", is enough)
- Photo
- GPA, unless you're early career and it helps
- Skill bars, ratings, or percentages next to skills

## Section rebuild gate

Use this when a section isn't working (a summary that doesn't land, a role that
reads junior), instead of tinkering line by line.

1. Re-read the standard for that section on this page.
2. Read the same section in 2 to 4 variants that got traction (a screen or an
   interview). Note what they do that this one doesn't.
3. Name the gaps in one line each.
4. Map each gap to what this JD asks for.
5. Rebuild the section from the bullet bank and canon, not from the old text.
6. Verify: `boulder claims`, then the standard's checklist.

## Compose procedure

1. **Application folder.** `boulder new-app` creates `applications/<slug>/`.
   Save the JD text there (postings disappear).
2. **Read the JD.** List every ask: required skills, scope, level signals,
   domain, tools. Map each to theme tags.
3. **Variant file.** Copy `variants/_TEMPLATE.md` to
   `variants/<company>-<role>.md`. Fill the frontmatter: `target_company`,
   `target_role`, `jd_url`, `status: draft`, `track`.
4. **Read the employer cards** in `honesty/canon.md` for every employer you'll
   list.
5. **Pull bullets** from `bullet-bank.md` by theme tag and track, across all
   roles, not just the latest. Skip any bullet tagged `unverified` (confirm it
   first, or leave it out). Record the keys in `claims_map`.
6. **Tighten.** Keep every number exact. Cut what this JD doesn't care about.
   Use the JD's words only where they honestly describe what you did.
7. **Order** bullets by the scope-calibration gate.
8. **Summary** per the Professional Summary standard, compressed from the
   positioning in `strategy.md`.
9. **JD-coverage pass** (below).
10. **Lint.** `boulder claims <slug>`. Every failure is fixed upstream in the
    bullet bank or canon, then carried into the variant.
11. **Render.** `boulder render <slug>`. Check the PDF: page count, nothing
    cut off, links work.
12. **Deliver** two things: the JD link and the PDF path.
13. **Track.** After you submit, `boulder track` records the application.

## JD-coverage pass

A variant can pass every lint and still fail to answer the job. Before you
render:

1. List every ask in the JD, one per line.
2. Mark each one against the draft body:
   - **ANSWERED:** a bullet or summary line gives direct evidence.
   - **THIN:** mentioned, but no number or named system behind it.
   - **ABSENT:** nothing in the draft speaks to it.
3. For each THIN or ABSENT ask, look in the bullet bank and stories for real
   evidence. Found it: add it. Didn't find it: write an honest-gap note in the
   variant's `notes` field (and prep an answer for the interview). Never
   invent evidence.
4. **Every addition is paid for by a named cut.** The page budget is fixed.
   Write down which bullet came out for each one that went in.
5. Re-read the top third of page one as the hiring manager would. The two
   asks they care most about should be answered there.

## Delivery

A variant is delivered as the job posting URL plus the rendered PDF. Not the
Markdown, not screenshots. You submit the application yourself.
