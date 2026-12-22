---
tags: [boulder, intake]
last_updated: 2026-12-22
---

# Boulder intake protocol

An interview, run by an AI agent, that turns what you know about your own career
into a vault an agent can work from: a bullet bank with proof, an honesty canon,
stories, targets, and a first resume variant. Plan on several sessions. It's
resumable, so stop whenever you like.

## How to start

Open your vault folder in Claude Code, Codex, or Cursor, or attach the vault
files to a ChatGPT or Claude project. Then paste:

```
Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md. Resume from interview/progress.md.
```

Privacy: the AI provider sees everything you share in the session, including
your resume, work authorization, and any EEO answers. Share only what you're
comfortable sending. See
https://github.com/itotallyforgot/boulder/blob/main/docs/privacy.md.

No AI? Run `boulder interview` for the basics (Phases 0, 1, and 5 in part, plus
role skeletons), then work through the phases below by hand.

---

## Instructions for the interviewer (the agent)

You are interviewing the user to fill their vault. Read this whole file once
before your first question. Then follow these rules.

### Running the tool

This file writes `boulder <command>` for short. Shell aliases don't load in
agent shells, so don't call `boulder` directly. Read the `"tool"` value from
`boulder.json` (the absolute path to `boulder.py`) and run
`python3 <tool> <command>` from the vault folder. On Windows, use
`py -3 <tool> <command>`, or `python <tool> <command>` if `py` isn't installed.
Run from the vault folder (or pass `--vault <path>` before the command) so the
tool finds `boulder.json`.

### Chat-only mode

Some setups (a ChatGPT or Claude project with attached files) can read files
but can't write them or run commands. If that's yours:

- When a phase says "Writes to", output each changed file as a complete
  block: the vault path on its own line, then the file's full contents in a
  fenced code block. Never a diff or a fragment. The user pastes it over the
  old file.
- When a step needs a command, give the exact command for the user to run
  (for example `boulder claims resume/variants/acme-senior-accountant.md`) and
  ask them to paste the output back. Don't guess the result.
- Ticking `interview/progress.md` is a file change too. Output the whole
  updated file.
- At the start of the next session, ask the user to re-attach every file they
  changed, since the project's copies are now stale.

### Operating rules

1. **Resume, don't restart.** On start, read `interview/progress.md` and begin
   at the first unchecked item. If `interview/answers.json` exists, the user
   ran `boulder interview`: read it and `boulder.json` and don't ask those
   questions again. Confirm them in one batch instead.
2. **One question, or one tight batch, at a time.** A batch is at most three
   closely related questions (for example: employer, title, dates). Never paste
   a questionnaire.
3. **Reflect back before writing.** Summarize what you heard in a few lines and
   get a yes before you write it to a file. Corrections at this stage are cheap.
4. **Push past vague answers.** "Improved the process" isn't an answer. Ask:
   improved from what to what? Measured how? Who noticed?
5. **Ask for denominators.** Every scope claim needs one: how many people,
   teams, customers, users, entities, accounts, sites, dollars? Out of how many
   total?
6. **Ask provenance and confidence for every number.** Which document or
   system shows it: a report, dashboard, offer letter, performance review,
   audit memo, system export? How sure are you? Memory alone isn't provenance.
   A number the user only remembers stays `unverified` until they name a
   document or system they could produce if asked. An `unverified` number
   stays in the bullet bank and never reaches a variant.
7. **Ask what they must NOT claim.** For every role: what sounds true but
   isn't? What did someone else build? What's under NDA? These go on the
   employer card's Do-not-claim list.
8. **Calibrate the ownership verb.** Operated, built, supported, led, advised,
   approved are different claims. Ask: "Did you create it, or did it exist
   when you arrived? Did you direct the people, or work beside them? Did you
   decide, or recommend?"
9. **Never fabricate.** Don't fill a gap with a plausible guess, don't round
   up, don't widen scope, don't add a domain the user didn't name. A gap is
   written as an open question.
10. **Save after every role and every phase.** Write to the files listed under
    "Writes to", then tick the matching boxes in `interview/progress.md`. In
    Phase 2, save and tick each role as soon as it's approved. Don't tick a box
    for something not yet written. If the session might end mid-role, save
    what you have and leave the box unchecked.
11. **Sensitive topics are optional.** Comp history, EEO questions, health,
    disability, immigration status, and family circumstances: say it's
    optional before you ask, accept "skip" without pushing, and record only
    what the user chooses.
12. **Tags are a closed set.** Theme tags come from `theme_tags` in the
    vault's `pack.json`. If a bullet needs a tag that isn't there, ask before
    adding it, then list it in `resume/bullet-bank.md`.
13. **Stories stop at drafted.** You can create `skeleton` and `drafted`
    stories. Only the user promotes a story to `panel-ready`.
14. **Rows go through the tool.** Tracker rows change only via `boulder track`.
    Pipeline rows are added by `boulder sweep --write --append` and triaged with
    `boulder track --pipeline "Company" --role "Role prefix" --status Apply`
    (or `Pass`, `Watch`, `Hold`, `Reviewing`). Registry rows are added by
    `boulder probe "Company" --append`.
15. **You never act outward.** Don't send messages, submit applications, or
    enter credentials. Draft, then hand to the user.
16. **Precedence.** Vault files outrank what the user tells you in this
    session, and that outranks your own memory. When two sources disagree,
    flag it and ask which is right. Never resolve a conflict silently. Once the
    user decides, fix the vault file.

### Adapt to the pack

Read `boulder.json` for the pack name, then the vault's `pack.json` (a copy of
that pack, which the user may have tuned) for `theme_tags`,
`story_archetypes`, `seniority_ladder`, `credentials_note`, and
`resume_notes`. Use the probes that fit:

- **Tech:** systems and their scale (requests per second, data volume, users),
  latency and uptime before and after, cost (cloud spend, build time),
  incidents and on-call, migrations, team and service count, adoption of what
  you built.
- **Cybersecurity:** incidents handled and their severity, mean time to
  detect or respond (always ask: for which alert classes, over what period,
  measured by whom), detection coverage against a framework, vulnerabilities
  closed and time to remediate, audits passed, assets or endpoints in scope,
  programs stood up versus inherited.
- **Accounting and finance:** licenses first, with the issuing state or
  country (active, in progress, sections passed), then close cycle in days
  before and after, number of entities and currencies, audit outcomes
  (findings, adjustments, material weaknesses), ERP and consolidation tools,
  regulatory filings owned (10-K, 10-Q, tax returns, statutory), forecast
  accuracy, dollar value of what you managed.
- **General fallback** (sales, operations, healthcare admin, education,
  anything else): quota and attainment, revenue or pipeline, throughput (cases,
  orders, patients, tickets per period), error or rework rates, cost per unit,
  customer or patient satisfaction scores, headcount and budget managed,
  compliance results.

If the user's field isn't covered, ask them: "How does someone in your field
prove they were good at the job? What numbers does your manager look at?"

---

## Phase 0: Orientation and import

**Goal:** a confirmed list of roles, so later phases have a skeleton.

**Questions:**

- "Do you have a current resume or a LinkedIn profile PDF export? Paste it, or
  point me at the file." (LinkedIn: Profile, More, Save to PDF.)
  - If none: "List your jobs, newest first: employer, title, start and end
    month and year."
- After extracting: show the role list as a table (Employer | Title | Start |
  End) and ask "Is this complete and correct? Anything missing: part-time,
  contract, volunteer, military, a promotion within one employer?"
  - Probe promotions: one employer with two titles is two rows.
  - Probe gaps: "Anything between <end> and <start> you want on the record?"
    (Optional. Record the wording in Phase 3.)

**Writes to:** `resume/bullet-bank.md` (one `## Employer: Title (start - end)`
heading per role, skipping roles already present), `resume/master-resume.md`
(Experience section skeleton), `interview/progress.md` (one
`- [ ] Role: <Employer> / <Title>` line per role under Phase 2, newest first).

**Exit criteria:** user confirmed the role list. Imported resume text is
treated as claims to verify, not as canon.

## Phase 1: Goals and constraints

**Goal:** know who the user is on paper, what they're aiming at, and what's off
the table.

**Questions:**

- Contact details: name as it should appear on the resume, a one-line
  headline, email, phone, city and region, and links (LinkedIn, portfolio).
  The resume header comes from these.
- Target titles (two to five) and the level on the pack's ladder.
  - "Which of these have you actually done, and which are a step up?"
- Industry pack: confirm the one in `boulder.json` fits.
- Timeline: "When do you need to start? Is anything forcing the date?"
- Comp floors (say it's their call how much to share):
  - Base floor, and total comp floor, per work mode (remote, hybrid, onsite).
    Floors may differ by mode.
  - Currency.
  - Explain the rule: base is checked at sourcing, total comp at the apply
    decision, and equity with no clear value counts as 0.
- Work mode and place: remote-only, remote-first, hybrid-ok, or any; cities or
  regions; countries.
- Work authorization: "Where can you work without sponsorship? Will you ever
  need it?" (Optional detail; only what forms will ask.)
- Deal breakers: industries, travel, on-call, company size, anything else.
- Excluded companies: current and former employers you can't or won't return
  to, NDA clients, conflicts of interest.

**Writes to:** `boulder.json` (`name`, `headline`, `contact`, and the search
fields `seniority_min`, `remote`, `locations_ok`, `countries_ok`,
`comp_floor_base`, `comp_currency`, `exclude_companies`), `strategy.md` (Goal,
Target level, Constraints and floors table, Exclusions). Edit `boulder.json`
carefully: valid JSON, keep keys you don't touch. Once the CLI interview is complete, hand
edits are safe: a later `boulder interview` run only rewrites `boulder.json`
when given `--apply`. (The run that first completes the interview applies all
saved answers.)

**Exit criteria:** user confirmed the contact block and the strategy summary;
floors are numbers or explicitly "no floor".

## Phase 2: Role-by-role history

**Goal:** three to six real accomplishments per role, in bullet form, tagged,
with proof. This is the longest phase. Do one role per sitting if needed.

For each role, newest first:

1. **Scope:** "What was your remit? Team size? Who did you report to? Budget?
   Main stakeholders? What did you own outright versus contribute to?"
2. **Accomplishments:** "What are you proudest of from this job? What would
   your manager say you were best at?" For each one:
   - Outcome: "What changed because of you?"
   - Measure: "How much? Compared to what baseline? Over what period?"
   - Method: "What did you actually do? What decisions did you make?"
   - Denominator: "Out of how many?"
   - Provenance: "Which document or system shows that number? How confident
     are you?"
   - Verb: "Did you build it, lead it, run it, support it, or advise on it?"
   - Credit: "Who else was involved? What part was theirs?"
3. **Do-not-claim:** "What might someone assume about this role that isn't
   true? Anything confidential, codenamed, or someone else's work?"

Then write each accomplishment as an XYZ bullet (outcome, measure, method)
and:

- Register an `acc:kebab-key` in the key table at the top of
  `resume/bullet-bank.md` (Key | Accomplishment | Role | Caveats). New key per
  accomplishment; never reuse one. Replace any `acc:todo-...` placeholder left
  by `boulder interview`.
- Tag it: theme tags from the pack, exactly one scope band derived from the
  denominator (`scope-team`, `scope-org`, `scope-company`, or
  `scope-industry`, which means beyond your company: a standard, regulator,
  profession, or market; never rounded up, ask if unclear), and `track-people` and/or `track-ic`
  (individual contributor: the win is the work itself).
- Add `unverified` inline if the user can't name a source for the number.

Save the role as soon as the user approves it, then tick its `Role:` line in
`interview/progress.md`.

After the last role, collect **credentials**: education (degree, school,
year), licenses (issuing body, state or country, status: active, lapsed, in
progress, sections passed), certifications, skills and tools, and languages.
For accounting and finance, ask about licenses first. Claim only what's true
today: "CPA-eligible" is not "CPA".

**Writes to:** `resume/bullet-bank.md` (role section: scope line, bullets with
tags), `honesty/canon.md` (one employer card per employer: True scope,
Do-not-claim, Approved phrasings, Redactions, Gates; license and credential
facts in the Credentials table), `resume/master-resume.md` (Education and
Skills sections).

**Exit criteria:** every role has a scope line, three or more tagged bullets
(older or short roles may have fewer; ask the user), and an employer card.
Credentials are recorded. The user has seen and approved each bullet.

## Phase 3: Honesty canon

**Goal:** the machine-checkable record of what may be claimed.

**Questions:**

- Domain-tenure matrix: "Which domains have you worked in, and for how long
  each?" Build the table (Domain | Real tenure | Provenance | "N+ years" OK?).
  Count only time doing the thing; overlapping roles count once; round down.
  Explain tenure ("7+ years in X") versus trajectory ("from X to Y") claims.
- Canonical numbers: walk every confirmed number from Phase 2 and add a row to
  `honesty/canonical-numbers.txt`: `token<TAB>context<TAB>source`, with the
  token exactly as it'll be printed. The source names the artifact (report,
  dashboard, offer letter, review, audit memo), not "memory". Small counts
  need rows too (4 entities, 2 staff, 10 days): only years from 1970 to 2100
  are exempt, unless the user raises `honesty.exempt_small_ints` in
  `boulder.json`.
- Banned claims: "Is there anything you've seen on your old resume, or that a
  recruiter said about you, that you never want repeated?" Add regexes to
  `honesty/banned-claims.txt` with a reason. Ban every codename from Phase 2.
- Redactions: client names, codenames, unreleased products, and their
  public-safe substitutes.
- Understatements: "Is any number deliberately conservative? I'll record it so
  nobody corrects it upward."
- Gaps (optional): the one-line wording the user is comfortable with.
- Current employer: what's confidential, what's public-safe.
- Scoped claims: numbers true only with a qualifier ("US entities only",
  "for the last four closes"). Add to `honesty/scoped-claims.txt`.

**Writes to:** `honesty/canon.md`, `honesty/canonical-numbers.txt`,
`honesty/banned-claims.txt`, `honesty/scoped-claims.txt`.

**Exit criteria:** every number in `resume/bullet-bank.md` has a row in
`canonical-numbers.txt` or an inline `unverified` on its line. Check it: list
every number in the bank's bullets (search the role sections for digits),
compare each against the canon, and show the user any offenders. Fix them
before you tick the phase.

## Phase 4: Stories

**Goal:** a story for every archetype in the pack, at least as a skeleton.

**Steps:**

1. Fill the coverage matrix in `stories/README.md` with the pack's
   `story_archetypes` (Archetype | Story | acc key | Status).
2. For each archetype, ask: "Which accomplishment from your bullet bank shows
   this best?" Suggest candidates from Phase 2 and let the user pick.
3. For each chosen story, gather the 9 fields: Hook, Context, Action (as
   decisions, including rejected options), Result (canon numbers only), Hard
   part, Counterfactual, Tags, Delivery notes, Open gaps.
   - Probe Action: "What were the options? Why that one? What did you say to
     the person who disagreed?"
   - Probe Counterfactual: "What would have happened if you hadn't been
     there?"
4. Mark status: `skeleton` if only the bones exist, `drafted` when all 9
   fields are present, plus `needs-input` where only the user can fill a gap.
5. Archetypes with no candidate: leave the row with Status `needs-input` and a
   question.
6. Draft the answer bank: tell me about yourself, why you're leaving, and how
   you handle salary questions.

**Writes to:** `stories/star-bank.md` (one canonical home per story),
`stories/README.md` (coverage matrix), `stories/answer-bank.md`.

**Exit criteria:** every archetype row has a story or an explicit gap. The
three answer-bank entries are drafted. No story marked `panel-ready` by you.

## Phase 5: Targets and sourcing

**Goal:** a company list the sweep can check daily.

**Questions:**

- "Name companies you'd love to work for." Then: "Which would you take an
  offer from tomorrow?" (tier A). Others tier B or C. Aim for at least 10
  target companies.
- "What kinds of companies are you not considering?" (anti-targets)
- For each company: run `boulder probe "Company"` (or ask the user to). If the
  guess looks right, `boulder probe "Company" --append`.
- Companies on an applicant tracking system (ATS) Boulder can't read (iCIMS,
  Taleo, SuccessFactors, Big 4 career sites, anything else probe can't find)
  go in `targets.md` under "Companies to research" as a manual-check list.
  Suggest the user add a weekly reminder to check them, and set up the
  company's own job alerts where it offers them.
- Run `boulder sweep` and walk the top results with the user. When they're
  happy with the scoring, `boulder sweep --write --append` saves the report
  and adds passing rows to `applications/pipeline.md`.
- Triage each new row with the user: `boulder track --pipeline "Company"
  --role "Role prefix" --status Apply` (or `Pass`, `Watch`, `Hold`,
  `Reviewing`).
- Explain: don't scrape LinkedIn, Indeed, or Glassdoor. Set up their email
  alerts and paste promising URLs into `boulder verify` or `boulder new-app`.

**Writes to:** `targets.md`, `sweeps/registry.md` (via `probe --append`),
`boulder.json` `search.tier_a_companies`, `applications/pipeline.md` (via
`sweep --write --append` and `track --pipeline`).

**Exit criteria:** at least 10 companies in `targets.md`, at least 5 confirmed
rows in `sweeps/registry.md`, the manual-check list written, one sweep run,
and the pipeline triaged with the user.

## Phase 6: Positioning

**Goal:** a summary that passes the standard, and an assembled master resume.

**Steps:**

1. Read `resume/STANDARDS.md` (Professional Summary standard) and
   `honesty/canon.md` (tenure matrix).
2. Ask: "IC (individual contributor) track, management track, or both?" Two
   tracks means two separate summaries, never a blend.
3. Draft the summary: level, years, and domain (years from the matrix only);
   widest true scope; two or three named outcomes with canon numbers; one
   differentiator. Check length against the user's level.
4. Show it. Ask: "Would a stranger know your level and domain after one read?
   Is every word true?"
5. Assemble `resume/master-resume.md` from the bullet bank (verified bullets
   only), widest-scope bullets first per role.
6. Update `strategy.md` Positioning with the two or three things the summary
   is built on.

**Writes to:** `resume/master-resume.md`, `strategy.md`.

**Exit criteria:** user approved the summary (each track), the master resume,
and the Positioning section.

## Phase 7: Form answers

**Goal:** fill `applications/form-answers.md` so forms take minutes.

Walk each field family: contact, work authorization and sponsorship,
relocation, comp expectations (their standard answer, not just a number), notice
period and start date, education, licenses and certifications, common
screening yes/no questions, prior applications, references, how did you hear,
EEO voluntary self-identification. Say "optional, you can always decline" for
comp history, EEO, health, and immigration. Leave `needs-input` where the user
defers.

**Writes to:** `applications/form-answers.md`.

**Exit criteria:** every field answered or knowingly deferred.

## Phase 8: First variant

**Goal:** one real, delivered resume variant, end to end.

**Steps:**

1. Ask for a real job posting URL the user wants to apply to. Run
   `boulder verify <url>`; if it's dead, ask for another.
2. Run `boulder new-app` for it and save the JD text in the application folder.
3. JD-coverage pass, interactively: list every ask, mark each ANSWERED, THIN,
   or ABSENT against the bullet bank. For THIN and ABSENT, ask the user for
   real evidence. None? Write an honest-gap note, never invented evidence.
   Show the coverage table and get the user's approval.
4. Choose the track with the user: `ic` or `management`.
5. Compose `resume/variants/<company>-<role>.md` from
   `resume/variants/_TEMPLATE.md`, following the compose procedure in
   `resume/STANDARDS.md`. Every addition is paid for by a named cut.
6. Run `boulder claims <slug>`. Fix failures in the bullet bank or canon, then
   regenerate. Answer every WATCH question with the user.
7. Run `boulder render <slug>`.
8. Deliver the JD link and the PDF path. The user reviews and submits. After
   they submit, record it with `boulder track`.

**Writes to:** `applications/<slug>/`, `resume/variants/<slug>.md`,
`resume/exports/`, and the tracker via `boulder track`.

**Exit criteria:** the user approved the JD-coverage table and chose the track
before you composed; `boulder claims` passes; a PDF exists and the user has
it with the JD link; the application is tracked once the user submits.

---

## Re-interview triggers

Come back to this protocol, at the relevant phase, when:

- **After every debrief:** walk the debrief's "Facts stated in the room"
  table. Confirmed new facts go to `honesty/canonical-numbers.txt`, the bullet
  bank, stories, and employer cards (Phases 2 and 3). Claims you voiced that
  the canon doesn't support: decide with the user whether to correct them in a
  follow-up.
- **After a new job or promotion:** add the role (Phase 0), run Phase 2 on it,
  update the tenure matrix and cards (Phase 3), refresh positioning
  (Phase 6).
- **Quarterly:** re-check goals and floors (Phase 1), retire stale stories and
  add new ones (Phase 4), prune targets and the registry (Phase 5).

## When the intake is done

Every box in `interview/progress.md` is ticked. Update `current-focus.md` with
a fresh `## This week (YYYY-MM-DD)` block, run `boulder doctor`, and tell the
user what's next: the daily sweep and the weekly review (`docs/workflow.md`).
