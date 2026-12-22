"""`doctor`: check python, optional tools, and vault health."""
import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path

from boulder import config, tracker

MAC_BROWSERS = [
    "Google Chrome.app/Contents/MacOS/Google Chrome",
    "Chromium.app/Contents/MacOS/Chromium",
    "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "Brave Browser.app/Contents/MacOS/Brave Browser",
]
PATH_BROWSERS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "msedge", "brave-browser"]
WIN_BROWSERS = [
    r"Google\Chrome\Application\chrome.exe",
    r"Microsoft\Edge\Application\msedge.exe",
    r"BraveSoftware\Brave-Browser\Application\brave.exe",
]


def find_browser():
    """Path to a Chromium-family browser that can print to PDF headless, or None."""
    if sys.platform == "darwin":
        for base in (Path("/Applications"), Path.home() / "Applications"):
            for rel in MAC_BROWSERS:
                if (base / rel).is_file():
                    return str(base / rel)
    for name in PATH_BROWSERS:
        found = shutil.which(name)
        if found:
            return found
    if os.name == "nt":
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            for rel in WIN_BROWSERS:
                if base and Path(base, rel).is_file():
                    return str(Path(base, rel))
    return None


def focus_staleness(vault, today=None):
    """-> (level, message) for current-focus.md: OK, WARN."""
    today = today or datetime.date.today()
    path = Path(vault) / "current-focus.md"
    if not path.is_file():
        return "WARN", "current-focus.md missing"
    text = path.read_text(encoding="utf-8-sig")
    m = re.search(r"^## This week \((\d{4}-\d{2}-\d{2})", text, re.M)
    d = tracker.parse_date(m.group(1)) if m else None
    if d is None:
        d = tracker.parse_date(tracker.frontmatter(text)[0].get("last_updated", ""))
    if d is None:
        return "WARN", "current-focus.md has no dated `## This week (YYYY-MM-DD)` block"
    age = (today - d).days
    if age > 7:
        return "WARN", "current-focus.md is %d days old; rewrite the This week block" % age
    return "OK", "current-focus.md updated %s" % d


def _data_rows(path):
    if not path.is_file():
        return 0
    return len(tracker.read_table(path.read_text(encoding="utf-8-sig"))[2])


def checks(vault_arg=None):
    """-> list of (level, message)."""
    out = []
    v = sys.version_info
    out.append(("OK" if v >= (3, 9) else "FAIL", "python %d.%d.%d (need 3.9+)" % v[:3]))

    try:
        vault = config.find_vault(vault_arg)
    except SystemExit as e:
        out.append(("FAIL", str(e)))
        vault = None
    cfg = None
    if vault:
        out.append(("OK", "vault %s" % vault))
        try:
            stored = json.loads((vault / config.CONFIG_NAME).read_text(encoding="utf-8-sig"))
            if not isinstance(stored, dict):
                raise ValueError("top level must be an object")
            out.append(("OK", "boulder.json parses"))
        except ValueError as e:
            out.append(("FAIL", "boulder.json doesn't parse: %s" % e))
            stored = None
        if stored is not None:
            pack = stored.get("pack") or "general"
            src = config.pack_source(vault, pack)
            if src.is_file():
                out.append(("OK", "pack %s (from %s)" % (pack, src)))
                cfg = config.load(vault)
            else:
                out.append(("FAIL", "pack %r not found; available: %s"
                            % (pack, ", ".join(config.list_packs()))))
    if cfg and cfg.get("tool"):
        if Path(cfg["tool"]).is_file():
            out.append(("OK", "tool %s" % cfg["tool"]))
        else:
            out.append(("WARN", "tool %s doesn't exist (moved the Boulder folder?). Edit \"tool\" in "
                        "boulder.json to the new path of boulder.py, and update your boulder alias "
                        "or function to match" % cfg["tool"]))
    if cfg:
        out.append(("OK" if cfg.get("name") else "WARN",
                    "name: %s" % (cfg.get("name") or "empty (set it in boulder.json or run boulder interview)")))
        contact = cfg.get("contact") or {}
        empty = [k for k in ("email", "phone", "location") if not contact.get(k)]
        out.append(("WARN" if empty else "OK",
                    "contact: missing %s" % ", ".join(empty) if empty else "contact filled"))
        n = len(cfg["search"].get("domains_core") or [])
        out.append(("OK" if n else "WARN", "search domains: %d core" % n if n
                    else "no search domains in your config or pack"))

    browser = find_browser()
    out.append(("OK", "browser for render: %s" % browser) if browser else
               ("WARN", "no headless Chrome/Chromium/Edge/Brave; render writes HTML only"))
    for tool, why in (("pdftotext", "ATS text checks"), ("pdfinfo", "page count check"),
                      ("ffmpeg", "transcribe.sh"), ("git", "version history")):
        found = shutil.which(tool)
        out.append(("OK", "%s: %s" % (tool, found)) if found else
                   ("WARN", "%s not found (%s skipped)" % (tool, why)))
    whisper = shutil.which("whisper-cli")
    out.append(("OK", "whisper-cli: %s" % whisper) if whisper else
               ("WARN", "whisper-cli not found (transcribe.sh needs it, from whisper.cpp). The `whisper` "
                "Python package works on its own but transcribe.sh doesn't use it"))

    if vault:
        fails, warns = tracker.lint_vault(vault)
        out.append(("WARN" if fails else "OK", "tracker lint: %d failure(s), %d warning(s)%s"
                    % (len(fails), len(warns), " (run boulder lint)" if fails else "")))
        out.append(focus_staleness(vault))
        prog = Path(vault) / "interview" / "progress.md"
        if prog.is_file():
            text = prog.read_text(encoding="utf-8-sig")
            done = len(re.findall(r"^\s*- \[[xX]\]", text, re.M))
            todo = len(re.findall(r"^\s*- \[ \]", text, re.M))
            out.append(("OK" if todo == 0 and done else "WARN",
                        "intake: %d of %d steps done" % (done, done + todo)))
        else:
            out.append(("WARN", "interview/progress.md missing"))
        rows = _data_rows(Path(vault) / "sweeps" / "registry.md")
        out.append(("OK" if rows else "WARN", "registry: %d board(s) in sweeps/registry.md" % rows))
        canon = Path(vault) / "honesty" / "canonical-numbers.txt"
        n = 0
        if canon.is_file():
            n = sum(1 for l in canon.read_text(encoding="utf-8-sig").splitlines()
                    if l.strip() and not l.lstrip().startswith("#"))
        out.append(("OK" if n else "WARN",
                    "honesty canon: %d number(s) in canonical-numbers.txt" % n if n
                    else "honesty canon is empty; claims will fail every number"))
    return out


def run(args):
    results = checks(getattr(args, "vault", None))
    for level, msg in results:
        print("%-4s %s" % (level, msg))
    fails = sum(1 for level, _ in results if level == "FAIL")
    warns = sum(1 for level, _ in results if level == "WARN")
    print("doctor: %d fail, %d warn" % (fails, warns))
    return 1 if fails else 0


def add_parser(sub):
    p = sub.add_parser("doctor", help="check your setup and vault health")
    p.set_defaults(func=run)
