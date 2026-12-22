"""`init`: copy vault-template/ into a new folder and write boulder.json."""
import copy
import os
import shutil
import subprocess
import sys
from pathlib import Path

from boulder import config

GITIGNORE = """resume/exports/
*.wav
*.m4a
*.mp3
*.mp4
.obsidian/workspace*
.DS_Store
"""


def _copy_tree(src, dest, skipped):
    """Copy src into dest file by file; never overwrite, record what was skipped."""
    for root, _, files in os.walk(src):
        rel = Path(root).relative_to(src)
        (dest / rel).mkdir(parents=True, exist_ok=True)
        for name in files:
            target = dest / rel / name
            if target.exists():
                skipped.append(str(rel / name))
            else:
                shutil.copy2(os.path.join(root, name), target)


def _is_windows():
    return os.name == "nt"


def run(args):
    dest = Path(args.path).expanduser().resolve()
    template = Path(config.TEMPLATE_DIR)
    if not template.is_dir():
        print("GATE-FAIL vault template not found at %s. Your Boulder checkout looks incomplete; "
              "re-clone the repo." % template, file=sys.stderr)
        return 1
    packs = config.list_packs()
    if args.pack not in packs:
        print("unknown pack %r. Available: %s" % (args.pack, ", ".join(packs) or "(none found)"),
              file=sys.stderr)
        return 2
    if dest.exists() and not dest.is_dir():
        print("%s exists and isn't a folder" % dest, file=sys.stderr)
        return 1
    if dest.is_dir() and any(dest.iterdir()) and not args.force:
        print("%s isn't empty. Pick an empty folder, or pass --force to add missing files "
              "(existing files are never overwritten)." % dest, file=sys.stderr)
        return 1
    dest.mkdir(parents=True, exist_ok=True)

    skipped = []
    _copy_tree(template, dest, skipped)
    intake = Path(config.REPO_ROOT) / "interview" / "INTAKE.md"
    if intake.is_file() and not (dest / "interview" / "INTAKE.md").exists():
        (dest / "interview").mkdir(exist_ok=True)
        shutil.copy2(intake, dest / "interview" / "INTAKE.md")

    tool = str(Path(config.REPO_ROOT) / "boulder.py")
    cfg_path = dest / config.CONFIG_NAME
    if cfg_path.exists():
        skipped.append(config.CONFIG_NAME)
    else:
        cfg = copy.deepcopy(config.DEFAULTS)
        cfg["pack"] = args.pack
        cfg["name"] = args.name or ""
        cfg["tool"] = tool
        config.save(dest, cfg)
    if (dest / "pack.json").exists():
        skipped.append("pack.json")
    else:
        config.install_pack(dest, args.pack)
    ignore = dest / ".gitignore"
    if ignore.exists():
        skipped.append(".gitignore")
    else:
        ignore.write_text(GITIGNORE, encoding="utf-8")

    if args.git:
        if shutil.which("git"):
            if (dest / ".git").exists():
                print("git: already a repository, left alone")
            else:
                subprocess.run(["git", "init", "-q", str(dest)], check=False)
                print("git: initialized %s" % dest)
        else:
            print("WARN git not found; skipped `git init`")

    print("Vault created at %s (pack: %s)" % (dest, args.pack))
    if skipped:
        print("Left %d existing file(s) alone:" % len(skipped))
        for s in skipped:
            print("  " + s)
    if _is_windows():
        py = "py -3" if shutil.which("py") else "python"
        shell = """  1. Point the tool at this vault. Paste both lines into PowerShell, and add them to
     your $PROFILE to keep them (see docs/getting-started.md):
       $env:BOULDER_VAULT = "%s"
       function boulder { %s "%s" @args }""" % (dest, py, tool)
    else:
        shell = """  1. Point the tool at this vault (add both lines to ~/.zshrc or ~/.bashrc to keep them):
       export BOULDER_VAULT="%s"
       alias boulder='python3 "%s"'""" % (dest, tool)
    print("""
Next steps:
%s
  2. Open the folder as an Obsidian vault (or in any editor).
  3. Fill it in, either way:
       - open it with an AI agent and say:
         Read AGENTS.md, then run the Boulder intake in interview/INTAKE.md. Resume from interview/progress.md.
       - or run: boulder interview
  4. Check your setup: boulder doctor""" % shell)
    return 0


def add_parser(sub):
    p = sub.add_parser("init", help="create a new vault from the template")
    p.add_argument("path", help="folder to create (must be empty unless --force)")
    p.add_argument("--pack", default="general", help="industry pack (default: general)")
    p.add_argument("--name", help="your full name, as it should appear on your resume")
    p.add_argument("--git", action="store_true", help="run git init in the new vault")
    p.add_argument("--force", action="store_true",
                   help="allow a non-empty folder; only missing files are added")
    p.set_defaults(func=run)
