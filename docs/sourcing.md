# Sourcing

Sourcing fills `applications/pipeline.md` with roles worth a look. Boulder sweeps public job boards for companies you choose, filters out the obvious misses, and scores the rest against your constraints.

## Channels

Rough order of how often each one turns into an interview:

1. **Referrals and warm intros.** Someone who knows your work asks the hiring manager to look. Track people in `networking/people.md`.
2. **Recruiters who contact you** about a specific role.
3. **Direct applications to companies you've targeted**, found by `boulder sweep`.
4. **Job alert emails** from big job sites.
5. **Cold applications** to roles found by browsing.

Record the channel in every pipeline row. After a month, your weekly reviews will show which channels pay off for you.

## What Boulder fetches, and what it doesn't

Many companies post jobs on an applicant tracking system (ATS) with a public job board: Greenhouse, Lever, Ashby, Workday, SmartRecruiters. Those boards are published for anyone to read, and Boulder queries them directly.

Reading public job feeds at a polite rate is fine. The sweep uses limited parallelism and a few retries, not a flood. Still, respect each vendor's terms. Workday's endpoint isn't a documented public API, so keep your request volume low: sweep once a day, not every few minutes.

Companies on systems Boulder can't read (iCIMS, Taleo, SuccessFactors, Big 4 career sites) go in `targets.md` under "Companies to research". Check them by hand once a week.

Boulder does **not** scrape LinkedIn, Indeed, Glassdoor, or any site that needs you to sign in. Their terms forbid it, and it gets accounts banned. Instead:

- Turn on their email job alerts.
- When an alert has something good, copy the posting URL.
- Run `boulder verify <url>` to check it's live, then `boulder new-app` to start the application folder.

## The registry

`sweeps/registry.md` lists the boards to sweep:

```
| Company | ATS | Slug | Tier | Notes |
|---|---|---|---|---|
| Example Co | greenhouse | exampleco | A | |
| Acme Corp | workday | acme/wd5/External | B | |
```

- **ATS:** one of `greenhouse`, `lever`, `ashby`, `workday`, `smartrecruiters`.
- **Slug:** the company's board identifier. Workday slugs are `tenant/wdN/site` with a literal `wd` before the number, for example `acme/wd5/External`. A Greenhouse board on the EU host (`job-boards.eu.greenhouse.io`) is written `eu:<slug>`; probe writes that form for you.
- **Tier:** your interest level. Tier A companies get the full tier points in scoring.
- A slug of `TBD` or `DEAD` is skipped.

Don't know the slug? Let Boulder guess:

```sh
boulder probe "Example Co"            # prints a candidate registry row
boulder probe "Example Co" --append   # adds it to the registry
```

Probe can miss. If it finds nothing, open the company's careers page, click into one posting, and read the ATS and slug from the URL.

## Sweeping

```sh
boulder sweep                    # print a scored report
boulder sweep --write --append   # also save the report and add passing rows to the pipeline
```

- `--write` saves the report to `sweeps/logs/YYYY-MM-DD-sweep.md`.
- `--append` adds passing rows to `applications/pipeline.md` as `Sourced`. Without it, the pipeline isn't touched.
- `--body N` fetches the full job description for the top N results and rescores them, catching residency limits ("must live in X") and comp stated in the text. It costs one extra request per posting.
- `--full` also lists open pipeline rows whose postings are still live, so you can see what's waiting on you.
- `--company "Acme Corp"` sweeps one board. `boulder sweep --help` lists the rest.

Triage the new rows with `boulder track --pipeline "Acme Corp" --role "Senior" --status Apply` (or `Pass`, `Watch`, `Hold`, `Reviewing`).

A sweep that fetches zero postings exits non-zero. A network failure never looks like "no jobs". If a board errors, the report says so; it doesn't quietly drop the company.

## The scoring rubric

Every posting first passes **gates** (hard filters). Anything that fails a gate is dropped:

- Title matches a `title_veto` term (from `boulder.json` or your pack).
- Seniority is below your `seniority_min`.
- Company is on your `exclude_companies` list.
- Location or work mode doesn't fit `remote`, `locations_ok`, and `countries_ok`.

Survivors get a weighted fit score out of 100. Default weights, set in `boulder.json` under `weights`:

| Factor | Weight | What it measures |
|---|---|---|
| skill | 30 | Title and description match your core and adjacent domains |
| comp | 25 | Posted base pay against your `comp_floor_base` |
| mode | 20 | Remote, hybrid, or onsite against your preference |
| scope | 15 | Seniority level on your pack's ladder |
| tier | 10 | The company's tier in your registry, or `tier_a_companies` |

Rows at or above `threshold` (default 55) make the report. The pipeline shows the score as `NN (Sk C M Sc T)` so you can see which factor carried it.

Tune it. If good roles keep scoring low, the usual fix is your domain lists, not the weights. Add the words your field actually uses in titles to `search.domains_core` in `boulder.json`.

## Comp rules

- Check **base** at sourcing. If the posting shows a range, the comp factor uses it.
- Check **total comp** (base plus bonus plus equity) when you decide to apply.
- Equity you can't value (private company, no numbers given) counts as zero.
- Floors can differ by work mode. A fully remote role might clear a lower floor than an onsite one. Write those floors in `strategy.md`; `comp_floor_base` holds the one the sweep uses.

## Run it daily

Schedule `sweep --write --append` so the report is waiting each morning. Replace paths with yours.

**macOS or Linux, cron** (`crontab -e`), every day at 7:00:

```
0 7 * * * /usr/bin/python3 /path/to/boulder/boulder.py --vault ~/job-search sweep --write --append >> ~/job-search/sweeps/logs/cron.log 2>&1
```

**macOS, launchd.** Save as `~/Library/LaunchAgents/com.example.boulder-sweep.plist`, then run `launchctl load ~/Library/LaunchAgents/com.example.boulder-sweep.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.example.boulder-sweep</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>/path/to/boulder/boulder.py</string>
    <string>--vault</string>
    <string>/Users/you/job-search</string>
    <string>sweep</string>
    <string>--write</string>
    <string>--append</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>0</integer></dict>
</dict>
</plist>
```

launchd doesn't expand `~`, so use full paths.

**Windows, Task Scheduler** (PowerShell):

```powershell
$action  = New-ScheduledTaskAction -Execute "py" -Argument "-3 C:\path\to\boulder\boulder.py --vault $HOME\job-search sweep --write --append"
$trigger = New-ScheduledTaskTrigger -Daily -At 7am
Register-ScheduledTask -TaskName "Boulder sweep" -Action $action -Trigger $trigger
```

A laptop that's asleep at 7:00 skips the run. That's fine; run `boulder sweep --write --append` by hand when you sit down.
