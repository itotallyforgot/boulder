"""Command wiring. Each module exposes add_parser(subparsers) and run(args) -> int."""
import argparse
import importlib
import sys

from boulder import __version__

# Order here is the order shown in --help.
MODULES = ["init", "doctor", "interview", "sweep", "probe", "verify",
           "tracker", "apps", "weekly", "claims", "render", "transcript"]


def build_parser():
    p = argparse.ArgumentParser(
        prog="boulder",
        description="One must imagine the job seeker happy. Run a job search like a system.")
    p.add_argument("--version", action="version", version="boulder " + __version__)
    p.add_argument("--vault", help="path to your vault (default: $BOULDER_VAULT, or search upward for boulder.json)")
    sub = p.add_subparsers(dest="command", metavar="<command>")
    for name in MODULES:
        importlib.import_module("boulder." + name).add_parser(sub)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        return args.func(args) or 0
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        return 130
