from traj_audit.split import SEEN_TASKS, split_of


def test_already_seen_tasks_are_tuning():
    assert len(SEEN_TASKS) == 25
    assert all(split_of(t) == "tuning" for t in SEEN_TASKS)


def test_split_is_about_30_percent_tuning():
    n = sum(split_of(f"org__repo-{i}") == "tuning" for i in range(10_000))
    assert 2_800 < n < 3_200


def test_split_never_changes():
    # Buckets at the edges: 0 and 29 are tuning, 30 and 99 are heldout.
    assert split_of("org__repo-148") == "tuning"
    assert split_of("org__repo-25") == "tuning"
    assert split_of("org__repo-162") == "heldout"
    assert split_of("org__repo-284") == "heldout"
