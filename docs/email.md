# Email

A job search floods your inbox. A simple label model keeps the messages that matter in front of you. Boulder documents the pattern; it doesn't touch your mail.

## Use a dedicated address

If you can, use one email address only for the search. Filters stay simple, and nothing gets buried under personal mail.

## The label model

Three labels:

- **Aligned:** messages tied to an active application or a person you know. Recruiters at companies you applied to, hiring managers, referrers, scheduling. Read these the same day.
- **Review:** recruiter outreach and job alerts that might be relevant. Read in one batch, once a day.
- **Cold:** bulk recruiter blasts, marketing, newsletters. Skim weekly or never.

Anything unlabeled lands in the inbox, so new senders still get seen.

## Filter recipe

**Gmail** (Settings, See all settings, Filters and blocked addresses, Create a new filter):

1. **Aligned:** `from:(@acmecorp.com OR @globex.com OR greenhouse.io OR lever.co)` with your active companies' domains plus the domains of the applicant tracking systems (ATS) that send application updates. Apply label `Aligned`, never send to spam, mark important.
2. **Review:** `subject:(opportunity OR role OR position OR "job alert")`. Apply label `Review`, skip the inbox.
3. **Cold:** `unsubscribe (staffing OR "talent solutions" OR "hiring event")`. Apply label `Cold`, skip the inbox.

Order matters less in Gmail since every matching filter applies, so keep Aligned narrow and specific.

**Outlook** (Settings, Mail, Rules, Add new rule):

1. **Aligned:** condition "From" contains your active companies' domains and ATS domains. Action: move to folder `Aligned` (or categorize), mark as important. Enable "Stop processing more rules".
2. **Review:** condition "Subject includes" opportunity, role, position, job alert. Action: move to `Review`.
3. **Cold:** condition "Message body includes" unsubscribe plus staffing terms. Action: move to `Cold`.

Put Aligned first so it wins.

Update the Aligned list when you add an application. It's a 30-second step; do it right after `boulder new-app`.

## Correspondence logging

Every message you send about an application goes in that application's `correspondence-log.md`: date, to whom, channel, one-line summary. Received messages that change state (interview invite, rejection, offer) go there too. This log is what lets you, or an agent, answer "when did I last talk to them?" without searching your inbox, and it's what the tracker's Last touch should match.

## Why no inbox automation ships

Reading and labeling your mail automatically means storing mail credentials or OAuth tokens and running something with access to your whole inbox. That's a lot of trust for a small convenience, and it breaks Boulder's no-credentials rule. Filters built into your mail provider do most of the job with zero new access. If you want an agent to read mail, use your provider's own tools and keep that access out of the vault.
