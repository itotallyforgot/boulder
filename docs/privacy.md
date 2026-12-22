# Privacy

Your vault holds your contact details, comp history, work authorization, and other people's words from interviews. Keep it private.

## What lives where

| Where | What | Sensitivity |
|---|---|---|
| Boulder code folder | The tool and packs. No personal data. | Public |
| `boulder.json` | Name, email, phone, location, comp floor, excluded companies | High |
| `strategy.md`, `targets.md` | Goals, floors, companies you're avoiding and why | High |
| `honesty/` | What you must not claim, NDA redactions | High |
| `applications/` | Every company, status, correspondence, prep notes | High |
| `applications/<slug>/` transcripts | Other people's words | High, and not only yours |
| `networking/` | Names and notes about real people | High, and not only yours |
| Raw interview audio | Voices | Keep outside the vault entirely |

Boulder has no telemetry and makes no network calls except fetching public job boards (sweep, probe, verify).

## Rules

- **Never commit the vault to a public repo.** Check "Private" before your first push. If you ever push it public by mistake, deleting the repo isn't enough: assume it was copied, and rotate anything sensitive.
- **Never put the vault in a shared folder** (a team drive, a family shared album, a work laptop's synced folder).
- **Keep the vault off your current employer's devices and accounts.** Your job search isn't their business, and their devices may be monitored.
- **Raw audio stays outside the vault**, in a local folder that doesn't sync anywhere public.

## Before sharing a variant or a doc

Sometimes you'll want feedback from a friend, a mentor, or a forum. Before you share:

- Share the rendered PDF, not the variant Markdown. The frontmatter has `claims_map` and `notes` that can reveal more than you mean to.
- Remove your phone, email, and address if the audience doesn't need them.
- Check for NDA client names or internal codenames your canon says to redact.
- Never share your honesty files, tracker, or pipeline. They show every company you're talking to.

## Transcripts contain third-party speech

An interview transcript records what the interviewer said. They didn't agree to it leaving your private notes. Don't share transcripts, don't quote interviewers by name in anything public, and don't paste transcripts into tools that train on your input. Check your AI tool's data settings before you give it a transcript.

## AI agents

When an agent reads your vault, your data goes to that provider. Read their data retention and training policies and set them to the most private option. Give an agent only the files a task needs when you're using a chat product with uploads.
