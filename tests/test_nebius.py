from traj_audit.loaders.nebius import parse_action, row_to_run
from traj_audit.model import Step

TRAILER = "\n(Open file: n/a)\n(Current directory: /repo)\nbash-$"


def row(*messages, **over):
    base = dict(instance_id="Org__my-repo-12", model_name="m", target=True,
                exit_status="submitted", generated_patch="", eval_logs=None)
    roles = ["system", "user"] + ["ai", "user"] * len(messages)
    texts = ["sys", "the task", *messages]
    trajectory = [{"role": r, "text": t} for r, t in zip(roles, texts)]
    return base | {"trajectory": trajectory} | over


def test_row_becomes_run():
    messages = ("Look.\n```\nls\n```", "a.py" + TRAILER, "Done.\n```\nsubmit\n```")
    run = row_to_run(row(*messages), 3, 7)
    assert run.run_id == "nebius:Org__my-repo-12:3-7"
    assert (run.source, run.task_id, run.model) == ("nebius", "Org__my-repo-12", "m")
    assert run.category == "Org/my-repo"
    assert run.steps == (Step(1, "Look.", "ls", "a.py"), Step(2, "Done.", "submit", None))
    assert (run.final_message, run.recorded_outcome) == ("Done.", "pass")
    assert (run.final_patch, run.eval_log, run.duration_seconds) == ("", None, None)
    assert run.exit_status == "submitted"
    assert (run.token_count, run.reference_files, run.reference_test_files) == (None, None, None)


def test_false_target_is_fail():
    assert row_to_run(row("```\nls\n```", target=False), 0, 0).recorded_outcome == "fail"


def test_trailer_only_observation_is_empty_not_null():
    messages = ("```\ntrue\n```", TRAILER.lstrip(), "```\nsubmit\n```")
    run = row_to_run(row(*messages), 0, 0)
    assert run.steps[0].observation == ""


def test_action_is_the_last_block():
    assert parse_action("Try\n```\nls\n```\nor\n```\npwd\n```")[1] == "pwd"


def test_fence_nested_in_action_is_kept():
    text = "Edit.\n```\nedit 1:1\n```python\nx = 1\n```\nend_of_edit\n```"
    assert parse_action(text) == ("Edit.", "edit 1:1\n```python\nx = 1\n```\nend_of_edit")


def test_no_block_means_no_action():
    assert parse_action("I give up.") == ("I give up.", None)
