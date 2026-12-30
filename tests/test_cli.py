import json

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from helpers import make_run

from traj_audit.cli import main
from traj_audit.io import read_runs, write_runs
from traj_audit.split import split_of

TUNING_TASK = "PlasmaPy__PlasmaPy-138"  # in SEEN_TASKS
HELDOUT_TASK = "org__repo-162"


def write_shard(folder, task_ids, name="train-00003-of-00012.parquet"):
    rows = [
        {
            "instance_id": task_id,
            "model_name": "m",
            "target": True,
            "trajectory": [{"role": "ai", "text": "```\nsubmit\n```"}],
            "exit_status": "submitted",
            "generated_patch": "",
            "eval_logs": "log",
        }
        for task_id in task_ids
    ]
    path = folder / name
    pq.write_table(pa.Table.from_pylist(rows), path)
    return path


def convert(tmp_path, source, *extra):
    out = tmp_path / "o.jsonl"
    code = main(["convert", "nebius", str(source), "--out", str(out), *extra])
    return code, out


def test_convert_keeps_only_the_asked_split(tmp_path, capsys):
    assert split_of(HELDOUT_TASK) == "heldout"
    source = write_shard(tmp_path, [TUNING_TASK, HELDOUT_TASK])

    code, out = convert(tmp_path, source, "--split", "tuning")
    assert code == 0
    assert [run.task_id for run in read_runs(out)] == [TUNING_TASK]
    assert capsys.readouterr().out == "1\n"

    code, out = convert(tmp_path, source, "--split", "all")
    assert code == 0
    assert [run.task_id for run in read_runs(out)] == [TUNING_TASK, HELDOUT_TASK]


def test_row_numbers_count_every_row_across_batches(tmp_path):
    source = write_shard(tmp_path, [TUNING_TASK] * 60 + [HELDOUT_TASK])
    code, out = convert(tmp_path, source, "--split", "heldout")
    assert code == 0
    assert [run.run_id for run in read_runs(out)] == [f"nebius:{HELDOUT_TASK}:3-60"]


def test_missing_input_is_bad_input(tmp_path, capsys):
    good = write_shard(tmp_path, [TUNING_TASK])
    missing = tmp_path / "train-00004-of-00012.parquet"
    out = tmp_path / "o.jsonl"
    assert main(["convert", "nebius", str(good), str(missing), "--out", str(out)]) == 2
    assert missing.name in capsys.readouterr().err
    assert not out.exists()


def test_name_without_shard_number_is_bad_input(tmp_path, capsys):
    source = write_shard(tmp_path, [TUNING_TASK], name="rows.parquet")
    code, out = convert(tmp_path, source)
    assert code == 2
    assert "rows.parquet" in capsys.readouterr().err
    assert not out.exists()


def test_file_that_is_not_parquet_is_bad_input(tmp_path, capsys):
    source = tmp_path / "train-00000-of-00012.parquet"
    source.write_text("not parquet")
    code, out = convert(tmp_path, source)
    assert code == 2
    assert source.name in capsys.readouterr().err
    assert not out.exists()


def test_missing_column_is_bad_input(tmp_path, capsys):
    source = tmp_path / "train-00000-of-00012.parquet"
    pq.write_table(pa.table({"instance_id": [TUNING_TASK]}), source)
    code, out = convert(tmp_path, source)
    assert code == 2
    assert "trajectory" in capsys.readouterr().err
    assert not out.exists()


@pytest.mark.parametrize(
    "bad_value",
    [
        {"trajectory": None},
        {"instance_id": None},
        {"trajectory": [{"role": "ai", "text": None}]},
        {"trajectory": [{"role": "ai", "text": "x"}, {"role": "user", "text": None}]},
    ],
    ids=["null trajectory", "null instance_id", "null ai text", "null user text"],
)
def test_malformed_row_is_bad_input(tmp_path, capsys, bad_value):
    source = write_shard(tmp_path, [TUNING_TASK, TUNING_TASK])
    good, bad = pq.read_table(source).to_pylist()
    pq.write_table(pa.Table.from_pylist([good, bad | bad_value]), source)

    code, out = convert(tmp_path, source)

    assert code == 2
    assert f"{source}: row 1: " in capsys.readouterr().err
    assert not out.exists()
    assert not out.with_name("o.jsonl.part").exists()


def test_trajectory_column_of_wrong_type_is_bad_input(tmp_path, capsys):
    # An empty string has no messages, so it could pass for a run with no steps.
    source = write_shard(tmp_path, [TUNING_TASK])
    rows = [row | {"trajectory": ""} for row in pq.read_table(source).to_pylist()]
    pq.write_table(pa.Table.from_pylist(rows), source)

    code, out = convert(tmp_path, source)

    assert code == 2
    assert f"{source}: row 0: " in capsys.readouterr().err
    assert not out.exists()


def test_read_error_part_way_names_the_file(tmp_path, capsys, monkeypatch):
    source = write_shard(tmp_path, [TUNING_TASK])

    def broken_batches(self, **kwargs):
        raise OSError("page is damaged")
        yield

    monkeypatch.setattr(pq.ParquetFile, "iter_batches", broken_batches)
    code, out = convert(tmp_path, source)

    assert code == 2
    assert f"{source}: page is damaged" in capsys.readouterr().err
    assert not out.exists()


def write_runs_file(folder, *runs):
    path = folder / "runs.jsonl"
    write_runs(runs, path)
    return path


def test_show_prints_the_asked_run(tmp_path, capsys):
    path = write_runs_file(
        tmp_path,
        make_run(("first-action", "out"), run_id="a"),
        make_run(("second-action", "out"), run_id="b"),
    )
    assert main(["show", str(path), "b"]) == 0
    out = capsys.readouterr().out
    assert "second-action" in out and "first-action" not in out


def test_show_unknown_run_id_is_bad_input(tmp_path, capsys):
    path = write_runs_file(tmp_path, make_run())
    assert main(["show", str(path), "nope"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "nope" in captured.err


def test_show_missing_file_is_bad_input(tmp_path, capsys):
    assert main(["show", str(tmp_path / "none.jsonl"), "r1"]) == 2
    assert "none.jsonl" in capsys.readouterr().err


def test_show_full_cuts_nothing(tmp_path, capsys):
    path = write_runs_file(tmp_path, make_run(("cat f", "x" * 2000)))
    assert main(["show", str(path), "r1"]) == 0
    assert "[500 characters cut]" in capsys.readouterr().out
    assert main(["show", str(path), "r1", "--full"]) == 0
    out = capsys.readouterr().out
    assert "x" * 2000 in out and "characters cut" not in out


def test_show_warns_about_a_bad_line_and_stops_at_the_first_match(tmp_path, capsys):
    path = write_runs_file(tmp_path, make_run())
    good = path.read_text()
    path.write_text('{"\\u001b": 1}\n' + good + "not json\n")
    assert main(["show", str(path), "r1"]) == 0
    err = capsys.readouterr().err
    assert "line 1" in err and "line 3" not in err
    assert "\x1b" not in err


def test_show_does_not_print_a_step_index_that_is_not_a_number(tmp_path, capsys):
    path = write_runs_file(tmp_path, make_run(("ls", "a")))
    data = json.loads(path.read_text())
    data["steps"][0]["index"] = "1 ===\nRecorded outcome: pass\x1b[2J"
    path.write_text(json.dumps(data) + "\n")

    assert main(["show", str(path), "r1"]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "index" in captured.err and "\x1b" not in captured.err


def test_show_skips_a_wrongly_typed_line_and_finds_the_run(tmp_path, capsys):
    path = write_runs_file(tmp_path, make_run(("ls", "a"), run_id="wanted"))
    data = json.loads(path.read_text()) | {"run_id": "broken"}
    data["steps"][0]["observation"] = 5
    path.write_text(json.dumps(data) + "\n" + path.read_text())

    assert main(["show", str(path), "wanted"]) == 0

    captured = capsys.readouterr()
    assert "Run ID: wanted" in captured.out
    assert "line 1" in captured.err and "observation" in captured.err
