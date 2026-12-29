"""The traj-audit command. Exit codes: 0 ran, 2 bad input."""

import argparse
import sys
from pathlib import Path

from traj_audit.io import BadLine, read_runs, write_runs
from traj_audit.loaders import nebius
from traj_audit.render import DEFAULT_MAX_CHARS, clean, render_run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="traj-audit")
    commands = parser.add_subparsers(dest="command", required=True)

    convert = commands.add_parser("convert", help="turn a dataset into runs (JSONL)")
    convert.add_argument("source", choices=["nebius"])
    convert.add_argument("files", nargs="+", type=Path)
    convert.add_argument("--out", required=True, type=Path)
    convert.add_argument("--split", choices=["tuning", "heldout", "all"], default="all")
    convert.set_defaults(run=_convert)

    show = commands.add_parser("show", help="print one run as readable text")
    show.add_argument("runs", type=Path)
    show.add_argument("run_id")
    show.add_argument("--full", action="store_true", help="cut nothing")
    show.set_defaults(run=_show)

    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (OSError, ValueError) as error:
        print(f"traj-audit: {error}", file=sys.stderr)
        return 2
    return 0


def _convert(args: argparse.Namespace) -> None:
    for path in args.files:  # reject bad input before writing anything
        nebius.open_shard(path)
    # A damaged file can still fail half way, so the output gets its name last.
    part = args.out.with_name(args.out.name + ".part")
    try:
        count = write_runs(nebius.load(args.files, args.split), part)
        part.replace(args.out)
    finally:
        part.unlink(missing_ok=True)
    print(count)


def _show(args: argparse.Namespace) -> None:
    for item in read_runs(args.runs):
        if isinstance(item, BadLine):
            warning = f"skipped line {item.line}: {item.error}"
            print(f"traj-audit: {clean(warning)}", file=sys.stderr)
        elif item.run_id == args.run_id:
            max_chars = sys.maxsize if args.full else DEFAULT_MAX_CHARS
            print(render_run(item, max_chars))
            return
    raise ValueError(f"{args.runs}: no run with ID {clean(args.run_id)}")
