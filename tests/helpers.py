from traj_audit.model import Run, Step


def make_run(*pairs: tuple[str | None, str | None], **fields) -> Run:
    """A small made-up run with one step per (action, observation) pair."""
    steps = tuple(
        Step(index, None, action, observation)
        for index, (action, observation) in enumerate(pairs, start=1)
    )
    defaults = {
        "run_id": "r1",
        "source": "test",
        "task_id": "t1",
        "category": None,
        "model": None,
        "steps": steps,
    }
    return Run(**(defaults | fields))
