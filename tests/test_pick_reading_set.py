import pytest
from helpers import make_run
from pick_reading_set import main, read_facts

from traj_audit.io import write_runs
from traj_audit.split import split_of

TUNING_TASKS = [
    task for n in range(400) if split_of(task := f"org__repo-{n}") == "tuning"
]


def made_up_runs(count=40):
    """Runs with 1 to 4 steps: half short, half long, each half pass and fail."""
    return [
        make_run(
            *[("ls", "out")] * (1 + n % 4),
            run_id=f"r{n}",
            task_id=TUNING_TASKS[n],
            recorded_outcome="pass" if n % 8 < 4 else "fail",
        )
        for n in range(count)
    ]


def pick(tmp_path, capsys, runs):
    path = tmp_path / "runs.jsonl"
    write_runs(runs, path)
    code = main([str(path)])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err


def test_picks_five_from_each_group(tmp_path, capsys):
    runs = made_up_runs()
    code, ids, _ = pick(tmp_path, capsys, runs)
    assert code == 0 and len(set(ids)) == 20
    by_id = {run.run_id: run for run in runs}
    groups = [(by_id[i].recorded_outcome, len(by_id[i].steps) > 2) for i in ids]
    for group in [("pass", False), ("pass", True), ("fail", False), ("fail", True)]:
        assert groups.count(group) == 5
    assert groups != sorted(groups)  # the order does not show the groups
    assert pick(tmp_path, capsys, runs)[1] == ids


def test_picks_twenty_different_tasks(tmp_path, capsys):
    runs = made_up_runs()
    # A second run of every task, with the other outcome.
    again = [
        make_run(
            *[("ls", "out")] * len(run.steps),
            run_id=run.run_id + "-again",
            task_id=run.task_id,
            recorded_outcome="fail" if run.recorded_outcome == "pass" else "pass",
        )
        for run in runs
    ]
    _, ids, _ = pick(tmp_path, capsys, runs + again)
    by_id = {run.run_id: run for run in runs + again}
    assert len({by_id[i].task_id for i in ids}) == 20


def test_skips_runs_it_must_not_pick(tmp_path):
    heldout = "org__repo-162"
    assert split_of(heldout) == "heldout"
    good = made_up_runs(2)
    skipped = [
        make_run(("ls", ""), run_id="heldout", task_id=heldout, recorded_outcome="pass"),
        make_run(("ls", ""), run_id="no-outcome", task_id=TUNING_TASKS[50]),
        make_run(run_id="no-steps", steps=None, recorded_outcome="pass"),
    ]
    path = tmp_path / "runs.jsonl"
    write_runs(good + skipped, path)
    assert [fact.run_id for fact in read_facts(path)] == ["r0", "r1"]


def test_too_few_tasks_is_bad_input(tmp_path, capsys):
    code, ids, err = pick(tmp_path, capsys, made_up_runs(12))
    assert code == 2 and ids == []
    assert "5 different tasks" in err


def test_missing_file_is_bad_input(tmp_path, capsys):
    assert main([str(tmp_path / "none.jsonl")]) == 2
    assert "none.jsonl" in capsys.readouterr().err
