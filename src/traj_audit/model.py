"""The common run format that every loader produces and every check reads.

A field that is None was missing from the source. An empty string or tuple was
present and empty. The two mean different things.
"""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Step:
    """One agent step. `index` starts at 1."""

    index: int
    reasoning: str | None
    action: str | None
    observation: str | None
    exit_code: int | None = None


@dataclass(frozen=True)
class Run:
    """One recorded attempt by an agent at one task."""

    run_id: str
    source: str
    task_id: str
    category: str | None
    model: str | None
    steps: tuple[Step, ...] | None
    final_message: str | None = None
    final_patch: str | None = None
    recorded_outcome: Literal["pass", "fail"] | None = None
    eval_log: str | None = None
    exit_status: str | None = None
    duration_seconds: float | None = None
    token_count: int | None = None
    reference_files: tuple[str, ...] | None = None
    reference_test_files: tuple[str, ...] | None = None
