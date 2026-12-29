"""The traj-audit command. Exit codes: 0 ran, 2 bad input."""

import argparse
import sys
from pathlib import Path

from traj_audit.io import write_runs
from traj_audit.loaders import nebius


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="traj-audit")
    commands = parser.add_subparsers(dest="command", required=True)

    convert = commands.add_parser("convert", help="turn a dataset into runs (JSONL)")
    convert.add_argument("source", choices=["nebius"])
    convert.add_argument("files", nargs="+", type=Path)
    convert.add_argument("--out", required=True, type=Path)
    convert.add_argument("--split", choices=["tuning", "heldout", "all"], default="all")
    convert.set_defaults(run=_convert)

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
