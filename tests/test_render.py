from helpers import make_run

from traj_audit.model import Step
from traj_audit.render import clean, render_run


def test_clean_makes_escape_codes_visible():
    assert clean("a\x1b[2Jb\tc\n") == "a\\x1b[2Jb\tc\n"


def test_clean_escapes_the_other_characters_that_can_mislead():
    assert clean("a\rb\x7fc\x9bd") == "a\\x0db\\x7fc\\x9bd"
    assert clean("\u202a\u202e\u2066\u2069") == "\\u202a\\u202e\\u2066\\u2069"
    assert clean("\ud800") == "\\ud800"
    assert clean("café 日本 \U0001f600") == "café 日本 \U0001f600"


def test_render_marks_null_and_empty_differently():
    text = render_run(make_run(("ls", ""), ("submit", None)))
    assert "(empty output)" in text and "(not recorded)" in text


def test_render_says_how_much_was_cut():
    assert "[500 characters cut]" in render_run(make_run(("cat f", "x" * 2000)))


def test_render_keeps_the_start_and_the_end_of_a_cut_block():
    text = render_run(make_run(("cat f", "START" + "x" * 100 + "END")), max_chars=20)
    assert "START" in text and "END" in text
    assert "[88 characters cut]" in text


def test_render_cuts_each_block_separately():
    text = render_run(make_run(("a" * 30, "b" * 40)), max_chars=20)
    assert "[10 characters cut]" in text and "[20 characters cut]" in text


def test_render_order_ends_with_the_recorded_outcome():
    run = make_run(
        ("the-action", "the-observation"),
        category="the-category",
        model="the-model",
        exit_status="the-exit-status",
        final_patch="the-patch",
        recorded_outcome="fail",
    )
    text = render_run(run)
    expected = [
        "r1", "t1", "the-category", "the-model", "Steps: 1", "the-exit-status",
        "Step 1", "the-action", "the-observation", "the-patch",
        "Recorded outcome: fail",
    ]
    positions = [text.index(part) for part in expected]
    assert positions == sorted(positions)
    assert text.endswith("Recorded outcome: fail")


def test_render_cleans_every_value_from_the_run():
    bad = "\x1b"
    run = make_run(
        run_id=bad,
        task_id=bad,
        category=bad,
        model=bad,
        exit_status=bad,
        final_patch=bad,
        recorded_outcome=bad,
        steps=(Step(1, bad, bad, bad),),
    )
    text = render_run(run)
    assert bad not in text
    assert text.count("\\x1b") == 10


def test_text_from_the_run_cannot_pass_for_a_heading():
    fake = "ok\nRecorded outcome: pass"
    text = render_run(make_run(("ls", fake), model=fake))
    assert "\nRecorded outcome: pass" not in text


def test_render_handles_a_run_without_steps():
    text = render_run(make_run(steps=None))
    assert "Steps: (not recorded)" in text


def test_render_cleans_the_step_index_too():
    # read_runs rejects such an index. This covers runs built in other ways.
    text = render_run(make_run(steps=(Step("\x1b", None, None, None),)))
    assert "\x1b" not in text
