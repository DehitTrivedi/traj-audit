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
