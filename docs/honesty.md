# Honesty

## Why

Interviewers ask about the claims on your resume. If you inflate a number, the next question is "walk me through how you measured that," and you'll be improvising. One caught inflation costs more than the claim earned, and it makes the interviewer doubt the true things you said in the same hour.

AI tools make this worse. Models round up, merge two projects into one, and borrow phrases from the job description that you never earned, and the result reads well enough that you may not notice. Boulder keeps a written canon that outranks memory, plus a lint that runs before anything leaves the vault.

## The canon

`honesty/canon.md` is the source of truth. Precedence: vault files first, then what you tell an agent in the current session, then the agent's memory. When two disagree, the agent flags it and asks you. It never resolves a conflict silently, and the fix goes into the vault.

It holds:

- **Domain-tenure matrix.** `| Domain | Real tenure | Provenance | "N+ years" OK? |`. This is the only place a "10+ years of X" claim can come from. Tenure claims (years doing a thing) and trajectory claims (where you've been heading) are different; the matrix keeps them apart. A job description asking for "8+ years of revenue accounting" doesn't change your real number.
- **Per-employer cards.** For each job: true scope, a do-not-claim list, approved phrasings, redactions, and any gates (for example "the 40% figure must always appear with 'US entities'").
- **Credentials.** Education, licenses (issuer, state or country, status), and certifications, exactly as they may be printed.
- **Cross-cutting rules.** NDA and codename redaction. Deliberate understatements you chose and don't want an agent to "correct". How you describe employment gaps. Quarantine for current-employer material you can't share yet.

## The lint files

Separate fields with a TAB or two or more spaces. `#` starts a comment. A row with too few fields fails `boulder claims` as a FORMAT error.

**`honesty/canonical-numbers.txt`**: every number you may print, what it measures, and the document or system that shows it. Memory alone isn't a source: a number you only remember stays `unverified` in the bullet bank until you can name a report, dashboard, offer letter, review, or audit memo you could produce.

```
40%	close time cut, 10 days to 6, Globex, 4 US entities	close calendar export, FY2023 vs last 4 closes
6	business days to close after the rebuild, Globex	close calendar export, median of the last 4 closes
4	US entities whose close Jordan owns at Globex	Globex entity list in NetSuite
```

Every count needs a row, small ones included (4 entities, 10 days, 2 staff). Only years from 1970 to 2100 are exempt by default. If you want small integers exempt, set `"honesty": {"exempt_small_ints": 12}` (or another ceiling) in `boulder.json`; the default is 0.

**`honesty/banned-claims.txt`**: regexes that must never appear, with the reason.

```
, CPA\b|\blicensed CPA\b	CPA-eligible, not licensed; never imply licensure
built the close process	the process existed; Jordan rebuilt the calendar and checklist
```

**`honesty/scoped-claims.txt`**: claims that are true only with a qualifier nearby. If the claim appears without the qualifier within the window (default 120 characters), the lint fails.

```
40%	US entities	80
```

**`honesty/watch-claims.txt`**: inflation shapes that trigger a warning and a question you must answer. The template ships active rows for common shapes:

```
\b100%	Is this literally every case? What's the denominator?
\bsingle-handedly\b	Who else touched it? Would they agree?
\bspearheaded\b	Did you start it, or join it? Pick the true verb.
```

## What `boulder claims` does

Run it on a variant before you render:

- **Fails** (exit 1) if a banned claim matches, if a number in the variant isn't in `canonical-numbers.txt`, if a scoped claim appears without its qualifier, if the word `unverified` is still present, or if an honesty file has a malformed row.
- **Warns** on watch-claim matches and prints the question. You either fix the line or confirm it's true.

When it fails, fix the source: add the number to the canon with a real source, or fix the bullet in the bank. Don't hand-edit the variant to get past the lint.

## Examples

Jordan Example's bank has "Cut close from 10 business days to 6 (40%) `unverified`", because Jordan remembered the numbers but hadn't checked them. The variant pulls it, and `boulder claims` fails on `unverified`. Jordan exports the close calendar, confirms 10 days before the rebuild and a median of 6 over the last four closes, adds `10`, `6`, and `40%` to `canonical-numbers.txt` with that export as the source, and drops the tag.

The bank also has "Renegotiated $1.2M in annual vendor spend `unverified`". Jordan can't find the savings memo, so the bullet stays in the bank and out of every variant.

An agent drafts "Spearheaded the close process redesign". The watch list asks: did you start it, or join it? The Globex card says the process existed and Jordan rebuilt the calendar and checklist. The line becomes "Rebuilt the close calendar and reconciliation checklist in NetSuite".

The job description wants "10+ years in accounting". Jordan's matrix row says 7+ years, with provenance. The summary says "7+ years in accounting", and the JD-coverage pass marks the years ask THIN with an honest-gap note.
