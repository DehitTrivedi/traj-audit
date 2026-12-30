"""Fixed split of tasks into "tuning" and "heldout".

Rules are designed by looking at tuning tasks and measured on heldout tasks,
so a task must always land in the same split. The split is by task, not by
run, so no task is in both. The tasks in SEEN_TASKS were already looked at
while designing the rules, so they are forced into tuning and can never be
used to measure them. Other tasks go to tuning when their hash falls in the
first 30 buckets of 100.
"""

import hashlib
from typing import Literal

SEEN_TASKS: frozenset[str] = frozenset(
    """
    AnalogJ__lexicon-336 Azure__azure-functions-python-worker-890
    Melevir__cognitive_complexity-15 PlasmaPy__PlasmaPy-138 andrewgodwin__urlman-12
    carsonyl__pypac-69 collective__zpretty-36 cuthbertLab__music21-958
    django-money__django-money-689 dropbox__stone-131 getnikola__nikola-3504
    glotzerlab__signac-flow-738 inducer__pymbolic-58 joke2k__faker-1569
    kiorky__croniter-69 sqlfluff__sqlfluff-2386 sqlfluff__sqlfluff-3411
    sqlfluff__sqlfluff-4997 thesimj__envyaml-10 tobymao__sqlglot-2486
    tobymao__sqlglot-2769 uncscode__particula-208 urllib3__urllib3-1657
    wesleybowman__UTide-79 zamzterz__Flask-pyoidc-57
    """.split()
)


def split_of(task_id: str) -> Literal["tuning", "heldout"]:
    """Return the split for a task id. The answer never changes between runs."""
    if task_id in SEEN_TASKS:
        return "tuning"
    bucket = int(hashlib.sha256(task_id.encode()).hexdigest(), 16) % 100
    return "tuning" if bucket < 30 else "heldout"
