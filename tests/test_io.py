import json

import pytest

from helpers import make_run
from traj_audit.io import BadLine, read_runs, write_runs


def test_round_trip_keeps_null_and_empty_apart(tmp_path):
    run = make_run(("ls", ""), ("submit", None), final_patch="", eval_log=None)
    write_runs([run], tmp_path / "r.jsonl")
    assert list(read_runs(tmp_path / "r.jsonl")) == [run]


def test_round_trip_restores_tuples_and_missing_steps(tmp_path):
    runs = [
        make_run(("ls", "a"), reference_files=("a.py",), reference_test_files=()),
        make_run(run_id="r2", steps=None),
    ]
    assert write_runs(iter(runs), tmp_path / "r.jsonl") == 2
    assert list(read_runs(tmp_path / "r.jsonl")) == runs


def test_lone_surrogate_survives(tmp_path):
    run = make_run(("echo", "bad \ud800 text"))
    write_runs([run], tmp_path / "r.jsonl")
    assert list(read_runs(tmp_path / "r.jsonl")) == [run]


def test_bad_lines_are_reported_and_do_not_stop_the_batch(tmp_path):
    p = tmp_path / "r.jsonl"
    write_runs([make_run(("ls", "a"))], p)
    good = p.read_text()
    p.write_text(good + "{broken\n" + '{"run_id": "x"}\n' + "\n" + good)
    out = list(read_runs(p))
    assert [type(x).__name__ for x in out] == ["Run", "BadLine", "BadLine", "Run"]
    assert [x.line for x in out[1:3]] == [2, 3]


@pytest.mark.parametrize(
    "change",
    [
        {"surprise": 1},
        {"steps": "ls"},
        {"steps": ["ls"]},
        {"steps": [{"index": 1}]},
        {"reference_files": "a.py"},
        {"reference_test_files": {}},
    ],
)
def test_wrong_shape_is_a_bad_line(tmp_path, change):
    p = tmp_path / "r.jsonl"
    write_runs([make_run(("ls", "a"))], p)
    p.write_text(json.dumps(json.loads(p.read_text()) | change) + "\n")
    [bad] = read_runs(p)
    assert isinstance(bad, BadLine) and bad.line == 1 and bad.error


@pytest.mark.parametrize("line", [b"[1, 2]\n", b'"text"\n', b"\xff\xfe\n"])
def test_line_that_is_not_a_utf8_json_object_is_a_bad_line(tmp_path, line):
    p = tmp_path / "r.jsonl"
    write_runs([make_run(("ls", "a"))], p)
    p.write_bytes(line + p.read_bytes())
    out = list(read_runs(p))
    assert [type(x).__name__ for x in out] == ["BadLine", "Run"]


def test_runs_are_written_one_at_a_time(tmp_path):
    p = tmp_path / "r.jsonl"
    big = make_run(("ls", "x" * 100_000))

    def runs():
        yield big
        yield big
        # Earlier runs are on disk before the next one is asked for.
        assert p.stat().st_size > 0
        yield big

    assert write_runs(runs(), p) == 3


def read_changed(tmp_path, run_changes=None, step_changes=None):
    """Write a good run, change some JSON values and read it back."""
    p = tmp_path / "r.jsonl"
    write_runs([make_run(("ls", "a"))], p)
    data = json.loads(p.read_text())
    data["steps"][0] |= step_changes or {}
    data |= run_changes or {}
    p.write_text(json.dumps(data) + "\n")
    [item] = read_runs(p)
    return item


@pytest.mark.parametrize(
    "name, value",
    [
        ("run_id", None), ("run_id", 1), ("source", None), ("task_id", []),
        ("category", 1), ("model", {}), ("final_message", 1), ("final_patch", []),
        ("recorded_outcome", "maybe"), ("recorded_outcome", True),
        ("eval_log", 1), ("exit_status", 0),
        ("duration_seconds", "1"), ("duration_seconds", True),
        ("token_count", 1.5), ("token_count", True),
        ("reference_files", [1]), ("reference_test_files", [None]),
    ],
)
def test_wrong_type_in_a_run_is_a_bad_line(tmp_path, name, value):
    bad = read_changed(tmp_path, run_changes={name: value})
    assert isinstance(bad, BadLine) and name in bad.error


@pytest.mark.parametrize(
    "name, value",
    [
        ("index", "1"), ("index", None), ("index", True), ("reasoning", 1),
        ("action", ["ls"]), ("observation", 5), ("exit_code", "0"),
        ("exit_code", False),
    ],
)
def test_wrong_type_in_a_step_is_a_bad_line(tmp_path, name, value):
    bad = read_changed(tmp_path, step_changes={name: value})
    assert isinstance(bad, BadLine) and name in bad.error


def test_null_is_allowed_in_optional_fields(tmp_path):
    run_names = [
        "category", "model", "final_message", "final_patch", "recorded_outcome",
        "eval_log", "exit_status", "duration_seconds", "token_count",
        "reference_files", "reference_test_files",
    ]
    step_names = ["reasoning", "action", "observation", "exit_code"]
    run = read_changed(
        tmp_path, dict.fromkeys(run_names), dict.fromkeys(step_names)
    )
    assert not isinstance(run, BadLine)


def test_whole_number_duration_is_allowed(tmp_path):
    assert read_changed(tmp_path, {"duration_seconds": 3}).duration_seconds == 3


def test_very_deeply_nested_json_is_a_bad_line(tmp_path):
    p = tmp_path / "r.jsonl"
    p.write_text("[" * 1_000_000 + "\n")
    [bad] = read_runs(p)
    assert isinstance(bad, BadLine)
