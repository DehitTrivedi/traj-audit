"""Read and write runs as JSONL, one run per line."""

import json
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

from traj_audit.model import Run, Step

NULL = type(None)

# The JSON value types that each field may have.
RUN_TYPES = {
    "run_id": (str,),
    "source": (str,),
    "task_id": (str,),
    "category": (str, NULL),
    "model": (str, NULL),
    "final_message": (str, NULL),
    "final_patch": (str, NULL),
    "recorded_outcome": (str, NULL),
    "eval_log": (str, NULL),
    "exit_status": (str, NULL),
    "duration_seconds": (int, float, NULL),
    "token_count": (int, NULL),
}
STEP_TYPES = {
    "index": (int,),
    "reasoning": (str, NULL),
    "action": (str, NULL),
    "observation": (str, NULL),
    "exit_code": (int, NULL),
}


@dataclass(frozen=True)
class BadLine:
    """A line that could not be read as a run. `line` starts at 1."""

    line: int
    error: str


def write_runs(runs: Iterable[Run], path: Path) -> int:
    """Write runs one at a time and return how many were written."""
    count = 0
    with open(path, "w", encoding="ascii") as file:
        for run in runs:
            # ensure_ascii escapes lone surrogates, which UTF-8 cannot hold.
            file.write(json.dumps(asdict(run), ensure_ascii=True) + "\n")
            count += 1
    return count


def read_runs(path: Path) -> Iterator[Run | BadLine]:
    """Yield each line as a Run, or a BadLine if it is broken. Skips blanks."""
    # Binary, so that bytes that are not UTF-8 spoil one line and not the batch.
    with open(path, "rb") as file:
        for number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                yield _to_run(json.loads(line.decode("utf-8")))
            # RecursionError is what very deeply nested JSON raises.
            except (ValueError, TypeError, RecursionError) as error:
                yield BadLine(number, str(error))


def _check_types(record: Run | Step, types: dict[str, tuple[type, ...]]) -> None:
    for name, allowed in types.items():
        # type() and not isinstance(), which would accept true and false as int.
        if type(getattr(record, name)) not in allowed:
            raise TypeError(f"{name} has the wrong type")


def _to_run(data: object) -> Run:
    """Build a Run from parsed JSON.

    The dataclasses raise TypeError for a missing or unknown field but accept
    any value, so the types are checked here. Lists are checked before tuple(),
    which would also accept a string or an object.
    """
    if not isinstance(data, dict):
        raise TypeError("line is not a JSON object")
    for name in ("steps", "reference_files", "reference_test_files"):
        value = data.get(name)
        if value is None:
            continue
        if not isinstance(value, list):
            raise TypeError(f"{name} is not a list")
        if name == "steps":
            data[name] = tuple(Step(**step) for step in value)
        else:
            data[name] = tuple(value)
    run = Run(**data)
    _check_types(run, RUN_TYPES)
    for step in run.steps or ():
        _check_types(step, STEP_TYPES)
    if run.recorded_outcome not in ("pass", "fail", None):
        raise ValueError('recorded_outcome is not "pass", "fail" or null')
    for name in ("reference_files", "reference_test_files"):
        if any(type(item) is not str for item in getattr(run, name) or ()):
            raise TypeError(f"{name} has an item that is not a string")
    return run
