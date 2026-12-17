"""atp: pick | convert | archive | publish"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from . import __version__
from .archive import build
from .gist import GhMissing, create
from .locate import Found, all_sessions, resolve
from .output import write_outputs
from .parse import load
from .redact import Redactor
from .redact_apply import redact_transcript


def _convert(
    found: Found, args: argparse.Namespace, out: Path | None = None, redact: Redactor | None = None
) -> tuple[Path, list[Path]]:
    t = load(found)
    if redact is not None:
        t = redact_transcript(t, redact)
    dest = out or Path(args.out or f"transcript-{found.path.stem[-8:]}")
    return dest, write_outputs(t, dest, args.format, args.single_file, args.max_lines)


def cmd_convert(args: argparse.Namespace) -> int:
    found = resolve(args.session, args.agent)
    redact = Redactor(args.redact_pattern) if args.redact or args.redact_pattern else None
    dest, files = _convert(found, args, redact=redact)
    for f in files:
        print(f)
    if redact:
        print(f"redacted: {redact.report()}", file=sys.stderr)
    return 0


def cmd_pick(args: argparse.Namespace) -> int:
    found = all_sessions(args.agent)[: args.limit]
    if not found:
        print("no sessions found", file=sys.stderr)
        return 3
    for i, item in enumerate(found, 1):
        t = load(item)
        print(f"{i:>3}. [{item.agent}] {t.title}  ({t.started[:16].replace('T', ' ')})")
    choice = input("number> ").strip()
    if not choice.isdigit() or not 1 <= int(choice) <= len(found):
        print("error: not a valid number", file=sys.stderr)
        return 2
    _, files = _convert(found[int(choice) - 1], args)
    for f in files:
        print(f)
    return 0


def cmd_archive(args: argparse.Namespace) -> int:
    stats = build(Path(args.out), args.agent, args.format, args.single_file, args.max_lines)
    print(f"archive {args.out}: {stats.rendered} rendered, {stats.skipped} unchanged")
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    found = resolve(args.session, args.agent)
    redact = None if args.no_redact else Redactor(args.redact_pattern)
    with tempfile.TemporaryDirectory(prefix="atp-") as tmp:
        args.format = "both"
        args.single_file = True
        _, files = _convert(found, args, Path(tmp), redact)
        print("files to upload:")
        for f in files:
            print(f"  {f.name} ({f.stat().st_size:,} bytes)")
        print(f"redaction: {'OFF (--no-redact)' if redact is None else redact.report()}")
        kind = "PUBLIC" if args.public else "secret"
        if not args.yes:
            if not sys.stdin.isatty():
                print("not confirmed (no terminal); pass --yes to upload", file=sys.stderr)
                return 1
            if input(f"Create a {kind} gist with these {len(files)} files? [y/N] ").strip().lower() not in ("y", "yes"):
                print("nothing uploaded")
                return 1
        try:
            print(create(files, args.public, f"Agent transcript: {found.path.stem[-8:]}"))
        except GhMissing as error:
            print(f"error: {error}", file=sys.stderr)
            return 4
        except RuntimeError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="atp", description="Export Claude Code and Codex transcripts to HTML and Markdown."
    )
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(s: argparse.ArgumentParser, session: bool = True) -> None:
        if session:
            s.add_argument("session", help="session id (prefix), a path, or 'last'")
        s.add_argument("--agent", choices=["all", "claude", "codex"], default="all")
        s.add_argument("--format", choices=["md", "html", "both"], default="both")
        s.add_argument("--single-file", action="store_true", help="one transcript.html with inline search")
        s.add_argument("--max-lines", type=int, default=80)
        s.add_argument("--redact-pattern", action="append", default=[], metavar="REGEX")

    c = sub.add_parser("convert", help="write Markdown and/or HTML for one session")
    common(c)
    c.add_argument("-o", "--out")
    c.add_argument("--redact", action="store_true", help="redact before writing (default for publish)")
    c.set_defaults(fn=cmd_convert)
    k = sub.add_parser("pick", help="choose a recent session from a numbered list")
    common(k, session=False)
    k.add_argument("-o", "--out")
    k.add_argument("--limit", type=int, default=20)
    k.set_defaults(fn=cmd_pick)
    a = sub.add_parser("archive", help="incremental HTML/Markdown archive of every session")
    common(a, session=False)
    a.add_argument("out")
    a.set_defaults(fn=cmd_archive)
    g = sub.add_parser("publish", help="redact, preview and upload a secret gist")
    common(g)
    g.add_argument("--public", action="store_true")
    g.add_argument("--yes", action="store_true")
    g.add_argument("--no-redact", action="store_true")
    g.set_defaults(fn=cmd_publish, out=None)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.fn(args))
    except LookupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 3
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
