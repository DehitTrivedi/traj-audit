"""Pick 20 tuning runs for a person to read, and print their run IDs.

Five runs come from each of four groups: pass or fail, crossed with more steps
than the median or not. No two come from the same task. The IDs are shuffled,
so their order does not show which group a run is in.
"""

import argparse
import random
import sys
from pathlib import Path
from statistics import median
from typing import NamedTuple

from traj_audit.io import BadLine, read_runs
from traj_audit.render import clean
from traj_audit.split import split_of

PER_GROUP = 5


class Facts(NamedTuple):
    """The little that is kept about each run, so a big file fits in memory."""

    run_id: str
    task_id: str
    outcome: str
    step_count: int


def read_facts(path: Path) -> list[Facts]:
    """Keep the tuning runs that have an outcome and steps."""
    facts = []
    for item in read_runs(path):
        if isinstance(item, BadLine):
            warning = f"skipped line {item.line}: {item.error}"
            print(clean(warning), file=sys.stderr)
        elif (
            item.recorded_outcome is not None
            and item.steps is not None
            # Reading a held-out run would spoil the measurement made on it.
            and split_of(item.task_id) == "tuning"
        ):
            facts.append(
                Facts(item.run_id, item.task_id, item.recorded_outcome, len(item.steps))
            )
    return facts


def pick(facts: list[Facts], rng: random.Random) -> list[str]:
    """Return the run IDs. Raises ValueError if a group is too small."""
    if not facts:
        raise ValueError("no tuning runs with an outcome and steps")
    middle = median(fact.step_count for fact in facts)
    picked, used_tasks = [], set()
    for outcome in ("pass", "fail"):
        for is_long in (False, True):
            group = [
                fact for fact in facts
                if fact.outcome == outcome and (fact.step_count > middle) == is_long
            ]
            rng.shuffle(group)
            chosen = 0
            for fact in group:
                if chosen < PER_GROUP and fact.task_id not in used_tasks:
                    picked.append(fact.run_id)
                    used_tasks.add(fact.task_id)
                    chosen += 1
            if chosen < PER_GROUP:
                length = "above" if is_long else "not above"
                raise ValueError(
                    f"cannot find {PER_GROUP} different tasks among runs that "
                    f"{outcome} with a step count {length} the median ({middle})"
                )
    rng.shuffle(picked)
    return picked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, help="runs as JSONL")
    args = parser.parse_args(argv)
    try:
        run_ids = pick(read_facts(args.runs), random.Random(0))
    except (OSError, ValueError) as error:
        print(f"pick_reading_set: {clean(str(error))}", file=sys.stderr)
        return 2
    for run_id in run_ids:
        print(clean(run_id))
    return 0


if __name__ == "__main__":
    sys.exit(main())
