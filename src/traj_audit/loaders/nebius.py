"""Load nebius/SWE-agent-trajectories Parquet shards as runs.

A row's trajectory is a list of messages: the system prompt, the task, then
"ai" and "user" messages in turn. Each "ai" message and the "user" message
after it make one step.
"""

import re
from collections.abc import Iterator
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from traj_audit.model import Run, Step
from traj_audit.split import split_of

COLUMNS = [
    "instance_id", "model_name", "target", "trajectory",
    "exit_status", "generated_patch", "eval_logs",
]

# The shell prompt that SWE-agent appends to every observation.
TRAILER = re.compile(r"\n*\(Open file: [^\n]*\)\n\(Current directory: [^\n]*\)\nbash-\$\s*\Z")


def _last_block(text: str) -> tuple[int, int, str] | None:
    """Return (start, end, body) of the last outermost fenced block, or None."""
    stack, last = [], None
    for m in re.finditer(r"^```(\S*)[ \t]*$", text, re.M):
        if stack and not m[1]:                 # a bare fence closes the open block
            opener = stack.pop()
            if not stack:
                last = (opener.start(), m.end(), text[opener.end():m.start()].strip("\n"))
        else:                                  # first fence, or a named one, opens
            stack.append(m)
    return last


def parse_action(text: str) -> tuple[str, str | None]:
    """Split an "ai" message into (reasoning, action).

    The action is the last fenced block and the reasoning is the text before it.
    """
    block = _last_block(text)
    if block is None:
        return text.strip(), None
    start, _, body = block
    return text[:start].strip(), body


def _clean_observation(text: str) -> str:
    # The added "\n" lets the pattern match an observation that is only a trailer.
    return TRAILER.sub("", "\n" + text).strip("\n")


def row_to_run(row: dict, shard: int, row_number: int) -> Run:
    """Turn one dataset row into a Run."""
    messages = row["trajectory"]
    if not isinstance(messages, list):  # "" would otherwise give a run with no steps
        raise TypeError("trajectory is not a list")
    steps = []
    for position, message in enumerate(messages):
        if message["role"] != "ai":
            continue
        reasoning, action = parse_action(message["text"])
        following = messages[position + 1 : position + 2]  # empty after the last one
        observation = None
        if following and following[0]["role"] == "user":
            observation = _clean_observation(following[0]["text"])
        steps.append(Step(len(steps) + 1, reasoning, action, observation))

    task_id = row["instance_id"]
    # "Org__my-repo-12" is issue 12 of the repo "Org/my-repo".
    category = task_id.rsplit("-", 1)[0].replace("__", "/", 1)
    return Run(
        run_id=f"nebius:{task_id}:{shard}-{row_number}",
        source="nebius",
        task_id=task_id,
        category=category,
        model=row["model_name"],
        steps=tuple(steps),
        final_message=steps[-1].reasoning if steps else None,
        final_patch=row["generated_patch"],
        recorded_outcome={True: "pass", False: "fail", None: None}[row["target"]],
        eval_log=row["eval_logs"],
        exit_status=row["exit_status"],
    )


def open_shard(path: Path) -> tuple[pq.ParquetFile, int]:
    """Open a shard and return it with its shard number.

    Raises OSError or ValueError, naming the file, if it cannot be used.
    """
    name = re.fullmatch(r"train-(\d{5})-of-\d{5}\.parquet", path.name)
    if name is None:
        raise ValueError(f"{path}: name is not train-NNNNN-of-NNNNN.parquet")
    try:
        file = pq.ParquetFile(path)
    except (OSError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from error
    missing = set(COLUMNS) - set(file.schema_arrow.names)
    if missing:
        raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
    return file, int(name[1])


def _read_rows(file: pq.ParquetFile, path: Path) -> Iterator[dict]:
    """Yield every row of a shard. A read error becomes a ValueError naming it."""
    batches = file.iter_batches(batch_size=50, columns=COLUMNS)
    while True:
        try:
            batch = next(batches, None)
            rows = None if batch is None else batch.to_pylist()
        except (OSError, ValueError, pa.ArrowException) as error:
            raise ValueError(f"{path}: {error}") from error
        if rows is None:
            return
        yield from rows


def load(paths: list[Path], split: str = "all") -> Iterator[Run]:
    """Yield the runs of each shard, keeping only the asked split.

    Raises OSError or ValueError, naming the file, on bad input.
    """
    for path in paths:
        file, shard = open_shard(path)
        # Every row is numbered, so a run id does not depend on the split.
        for row_number, row in enumerate(_read_rows(file, path)):
            try:
                if split != "all" and split_of(row["instance_id"]) != split:
                    continue
                run = row_to_run(row, shard, row_number)
            # What a null or a wrongly typed value raises.
            except (TypeError, KeyError, AttributeError) as error:
                raise ValueError(f"{path}: row {row_number}: {error!r}") from error
            yield run
