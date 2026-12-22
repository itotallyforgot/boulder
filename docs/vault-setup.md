# Vault setup

Your vault is a folder of plain Markdown and text files. Any editor works. Obsidian is the suggested one because it handles links between notes well and it's free to use.

## Obsidian

Obsidian is free to use. Sync and Publish are optional paid add-ons, and there's an optional commercial license. Check https://obsidian.md/pricing for current terms. Boulder doesn't need any add-on.

To open your vault: launch Obsidian, choose **Open folder as vault**, and pick the folder you created with `boulder init`.

Optional settings:

- **Files & links:** the template uses `[[wikilinks]]` and plain relative paths. Either link style is fine.
- **Files & links > Detect all file extensions:** turn this on so the `.txt` honesty files (`honesty/canonical-numbers.txt` and friends) show up in the file list.

No plugins are required.

## Syncing between machines (free options)

- **A private git repo** (GitHub, GitLab, Bitbucket, or a bare repo on your own server). Commit and push at the end of each session. This also gives you history, which is handy when you want to see what a resume said last month.
- **A cloud drive folder:** put the vault inside iCloud Drive, Dropbox, OneDrive, or Google Drive.
- **Syncthing:** peer to peer, no cloud account.

Pick one. Running two sync tools on the same folder causes conflicts.

## Warning: keep it private

Never put your vault in a public repo or a shared folder. It holds your contact details, comp history and floors, interview transcripts with other people's voices in them, notes about recruiters and hiring managers, and your honest list of things you must not claim. If you use git, check that the repo is **private** before your first push. See [privacy.md](privacy.md).

## Without Obsidian

Everything is plain text, so any of these work:

- VS Code (install the Markdown preview that ships with it, nothing else needed)
- Zettlr
- Logseq (open the folder as a graph)
- Any text editor: Notepad, TextEdit in plain-text mode, nano, vim
- GitHub's web editor on a **private** repo, if you're on a machine where you can't install anything

Wikilinks like `[[strategy]]` read fine as plain text: they point at `strategy.md` in the vault.

## What `boulder init` creates

See the vault layout in [ARCHITECTURE.md](ARCHITECTURE.md#vault-layout-what-init-creates). The short version: `START-HERE.md` and `AGENTS.md` at the top, your config in `boulder.json`, and folders for honesty, resume, stories, applications, sweeps, interview prep, networking, and weekly reviews.
