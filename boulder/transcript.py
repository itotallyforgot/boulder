"""`transcript merge`: two whisper SRTs (them + me) -> one speaker-labeled markdown transcript."""
import datetime
import re
import sys
from pathlib import Path

TIME = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})")
NOISE = re.compile(r"^(\s*[\[(][^\])]*[\])]\s*)+$")
PARAGRAPH_SECS = 45
REPEAT_MAX = 3


def parse_srt(text):
    """-> [(start_seconds, text)] with noise cues dropped."""
    text = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in block.strip().split("\n")]
        idx = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if idx is None:
            continue
        m = TIME.search(lines[idx])
        if not m:
            continue
        h, mi, s, ms = m.groups()
        start = int(h) * 3600 + int(mi) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000
        body = " ".join(l for l in lines[idx + 1:] if l)
        if body and not NOISE.match(body):
            cues.append((start, body))
    return cues


def collapse_repeats(cues):
    """A cue repeated more than REPEAT_MAX times in a row (whisper loops) becomes one."""
    out, i = [], 0
    while i < len(cues):
        j = i
        while j + 1 < len(cues) and cues[j + 1][1].lower() == cues[i][1].lower():
            j += 1
        run = j - i + 1
        if run > REPEAT_MAX:
            out.append((cues[i][0], cues[i][1] + " [repeat collapsed]"))
        else:
            out.extend(cues[i:j + 1])
        i = j + 1
    return out


def stamp(t):
    t = int(t)
    h, rem = divmod(t, 3600)
    return "%d:%02d:%02d" % (h, rem // 60, rem % 60) if h else "%02d:%02d" % (rem // 60, rem % 60)


def merge(streams):
    """streams: [(speaker, cues)] -> markdown body lines."""
    events = sorted((start, order, speaker, body)
                    for order, (speaker, cues) in enumerate(streams)
                    for start, body in collapse_repeats(cues))
    paras = []  # [start, speaker, [texts]]
    for start, _, speaker, body in events:
        if paras and paras[-1][1] == speaker and start - paras[-1][0] < PARAGRAPH_SECS:
            paras[-1][2].append(body)
        else:
            paras.append([start, speaker, [body]])
    return ["**[%s] %s:** %s" % (stamp(s), sp, " ".join(t)) for s, sp, t in paras]


def run(args):
    if args.mono:
        if args.files:
            print("--mono takes one file; drop the positional files", file=sys.stderr)
            return 2
        named = [("SPEAKER", args.mono)]
    elif len(args.files) == 2:
        named = [(args.them, args.files[0]), (args.me, args.files[1])]
    else:
        print("usage: transcript merge THEM.srt ME.srt -o OUT.md  (or --mono FILE.srt -o OUT.md)",
              file=sys.stderr)
        return 2
    streams = []
    for speaker, f in named:
        p = Path(f)
        if not p.is_file():
            print("not found: %s" % p, file=sys.stderr)
            return 2
        streams.append((speaker, parse_srt(p.read_text(encoding="utf-8-sig", errors="replace"))))
    lines = merge(streams)
    if not lines:
        print("no speech found after dropping noise cues", file=sys.stderr)
        return 3
    head = ["---", "sources: [%s]" % ", ".join(Path(f).name for _, f in named),
            "generated: %s" % datetime.date.today(), "---", ""]
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(head) + "\n\n".join(lines) + "\n", encoding="utf-8")
    print("wrote %s (%d paragraphs)" % (out, len(lines)))
    return 0


def add_parser(sub):
    p = sub.add_parser("transcript", help="merge interview SRT transcripts into labeled markdown")
    tsub = p.add_subparsers(dest="transcript_cmd", metavar="<action>")
    m = tsub.add_parser("merge", help="merge THEM.srt and ME.srt by time into one transcript")
    m.add_argument("files", nargs="*", help="THEM.srt ME.srt")
    m.add_argument("-o", "--output", required=True, help="output markdown file")
    m.add_argument("--mono", metavar="FILE", help="clean and format a single SRT with unknown speakers")
    m.add_argument("--me", default="Me", help="label for your channel (default: Me)")
    m.add_argument("--them", default="Interviewer", help="label for their channel (default: Interviewer)")
    m.set_defaults(func=run)
