# Getting started

This page takes you from a fresh download to your first sweep. Budget an hour for setup and the CLI intake, then a few longer sessions for the AI-led intake.

> **Opening a terminal.** Every command on this page is typed into a terminal.
>
> - **macOS:** open **Terminal** (Applications, Utilities, or search for it with Cmd-Space).
> - **Windows:** open **PowerShell** from the Start menu.
> - **Linux:** use any terminal.
>
> `cd <folder>` moves you into a folder; later commands run there. `~` means your home folder (for example `/Users/you` on macOS or `C:\Users\you` on Windows). In PowerShell, write `$HOME` instead of `~` when you pass a path to Boulder.

## 1. Get the code

Either:

- Download the ZIP from the GitHub repo page (green **Code** button, **Download ZIP**) and unzip it. The folder is named `boulder-main`. Rename it to `boulder` and move it somewhere permanent, like `~/tools/boulder`.
- Or clone it:

  ```sh
  git clone https://github.com/itotallyforgot/boulder.git ~/tools/boulder
  ```

The code folder and your vault are separate. Updating the code never touches your vault.

## 2. Check Python

Boulder needs Python 3.9 or newer and nothing else (standard library only).

```sh
python3 --version
```

If that fails or shows something older than 3.9:

- **macOS:** `xcode-select --install` gives you a usable `python3`, or install from python.org, or `brew install python`.
- **Windows:** install from python.org (tick "Add python.exe to PATH"). That installs the `py` launcher, so use `py -3` wherever these docs say `python3`, for example `py -3 boulder.py doctor`. Python from the Microsoft Store doesn't include `py`; use `python` instead (`python boulder.py doctor`).
- **Linux:** use your package manager, for example `sudo apt install python3` or `sudo dnf install python3`.

## 3. Create your vault

Pick a private folder for your job search and a pack that matches your field (`general`, `tech`, `cybersecurity`, `accounting-finance`; see [industries.md](industries.md)):

```sh
cd ~/tools/boulder
python3 boulder.py init ~/job-search --pack tech
```

Windows PowerShell:

```powershell
cd $HOME\tools\boulder
py -3 boulder.py init "$HOME\job-search" --pack tech
```

`init` copies `vault-template/` into the new folder and writes:

- `boulder.json`, your config. It includes `"tool"`, the absolute path to `boulder.py`, which AI agents use to run commands (see [ai-agents.md](ai-agents.md)).
- `pack.json`, a copy of the pack you chose. Boulder reads this copy, so you can edit it to tune title terms, theme tags, and story archetypes for your search. Keep its `name` field matching `pack` in `boulder.json`, or Boulder falls back to the original in `packs/`. If you later switch packs with `boulder interview --apply`, the new pack is copied in and your edited copy is saved as `pack.json.bak`.

Then it prints next steps for your operating system.

## 4. Make the command short

Tell Boulder where your vault lives and add a `boulder` shortcut, so every command works from any folder. `init` prints the exact lines with your paths filled in. Typing them into a terminal only lasts until you close that window, so put them in your shell profile.

macOS and Linux: add these to `~/.zshrc` (macOS default) or `~/.bashrc` (most Linux), then open a new terminal:

```sh
export BOULDER_VAULT="$HOME/job-search"
alias boulder="python3 $HOME/tools/boulder/boulder.py"
```

Windows PowerShell: add these to your `$PROFILE`, then open a new PowerShell window:

```powershell
$env:BOULDER_VAULT = "$HOME\job-search"
function boulder { py -3 "$HOME\tools\boulder\boulder.py" @args }
```

Two Windows snags:

- `$PROFILE` may not exist yet. Create it, then open it: `New-Item -Force -Path $PROFILE`, then `notepad $PROFILE`.
- If PowerShell refuses to load the profile ("running scripts is disabled"), allow local scripts for your account: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

From here on, the docs write `boulder <command>`. Without the shortcut, it's `python3 boulder.py <command>` from the code folder. You can also pass the vault per command with `boulder --vault ~/job-search <command>` (the flag goes before the command).

## 5. Open the vault

Open `~/job-search` as a vault in Obsidian (or any editor; see [vault-setup.md](vault-setup.md)). Read `START-HERE.md` first. It's a ten-minute orientation.

## 6. Run the intake

The intake fills your strategy, constraints, honesty canon, bullet bank, and stories. Two ways in, and you can do both:

**CLI intake (no AI needed).** Covers basics, goals, constraints, comp, target companies, and a role skeleton for each job.

```sh
boulder interview
```

It saves after every answer to `interview/answers.json`. Press Ctrl-C any time and rerun later to pick up where you stopped. Type `?` at a prompt for help. Your answers reach `boulder.json`, `strategy.md`, `targets.md`, and `resume/bullet-bank.md` in two cases only: the run that completes the interview for the first time writes all saved answers, including ones from earlier sittings, and `boulder interview --apply` writes them whenever you ask. Later runs write nothing without `--apply`, so hand edits to `boulder.json` are safe once the intake is complete. Other flags: `--section goals` to redo one section, `--reset` to start over.

**AI-led intake (the full interview).** Open the vault in Claude Code, Codex, Cursor, or a ChatGPT or Claude project with the vault files attached, and paste:

> Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md. Resume from interview/progress.md.

The agent interviews you role by role, pushes for real numbers and their sources, and writes everything back to the vault. Progress is checked off in `interview/progress.md`, so you can stop and resume across sessions. A chat project that can't write files gives you complete files to paste instead. See [ai-agents.md](ai-agents.md).

## 7. Check your setup

```sh
boulder doctor
```

Doctor checks your Python version, optional tools, and vault health. Fix anything it flags before going further. The optional tools, if you want them:

**poppler** (`pdftotext`, `pdfinfo`) adds page-count and applicant tracking system (ATS) parse checks to `render` and `claims --pdf`.

- macOS: `brew install poppler`
- Debian or Ubuntu: `sudo apt install poppler-utils`
- Windows: optional. Install it through conda (`conda install -c conda-forge poppler`) or skip it; rendering works without it.

**ffmpeg and whisper.cpp** transcribe recorded interviews (see [interviews.md](interviews.md)).

- macOS: `brew install ffmpeg whisper-cpp`
- Debian or Ubuntu: `sudo apt install ffmpeg`, then build whisper.cpp from source:

  ```sh
  git clone https://github.com/ggml-org/whisper.cpp
  cd whisper.cpp
  cmake -B build && cmake --build build -j --config Release
  ```

  The binary is `build/bin/whisper-cli`. Put it on your `PATH`.
- Windows: get ffmpeg from https://ffmpeg.org/download.html and a whisper.cpp build from its GitHub releases page, or run everything inside WSL (Windows Subsystem for Linux) with the Linux steps.

Then download a model from https://huggingface.co/ggerganov/whisper.cpp (files named `ggml-*.bin`). `medium.en` is the minimum for a transcript you'll actually read; `large-v3` is better if your machine can run it. `scripts/transcribe.sh` looks for `~/.local/share/whisper-models/ggml-medium.en.bin` unless you set `WHISPER_MODEL` to another file:

```sh
mkdir -p ~/.local/share/whisper-models
curl -L -o ~/.local/share/whisper-models/ggml-medium.en.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-medium.en.bin
```

## 8. First sweep

Add companies to `sweeps/registry.md`. The fastest way is to let Boulder guess each company's job board:

```sh
boulder probe "Example Co"
boulder probe "Example Co" --append
```

The first command prints a guess; `--append` adds it to the registry. Then sweep:

```sh
boulder sweep
boulder sweep --write --append
```

The first run prints a scored report. `--write` saves the report under `sweeps/logs/`, and `--append` adds passing roles to `applications/pipeline.md` as `Sourced`. Triage each new row with the tool:

```sh
boulder track --pipeline "Example Co" --role "Senior" --status Apply
```

Statuses: `Apply`, `Pass`, `Watch`, `Hold`, `Reviewing`. See [sourcing.md](sourcing.md) for the scoring rubric and how to schedule this daily.

## Next

- The weekly and daily loop: [workflow.md](workflow.md)
- Building resumes from your bullet bank: [resume.md](resume.md)
- Why the honesty canon exists: [honesty.md](honesty.md)
