"""Turn a run into text that is safe to print in a terminal and easy to read."""

import re

from traj_audit.model import Run

# Control characters except "\n" and "\t", the characters that reorder text on
# screen, and lone surrogates, which cannot be printed at all.
UNSAFE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ud800-\udfff]")

DEFAULT_MAX_CHARS = 1500


def clean(text: str) -> str:
    """Replace each unsafe character with its visible \\xNN or \\uNNNN code."""

    def escape(match: re.Match) -> str:
        code = ord(match[0])
        return f"\\x{code:02x}" if code <= 0xFF else f"\\u{code:04x}"

    return UNSAFE.sub(escape, text)


def _indent(text: str) -> str:
    # Only headings start at the left edge, so text from a run cannot fake one.
    return text.replace("\n", "\n    ")


def _field(name: str, value: object) -> str:
    """One "name: value" line."""
    shown = "(not recorded)" if value is None else clean(str(value))
    return f"{name}: {_indent(shown)}"


def _block(name: str, text: str | None, max_chars: int, empty: str = "(empty)") -> str:
    """A heading with the text under it. A long text loses its middle."""
    if text is None:
        shown = "(not recorded)"
    elif text == "":
        shown = empty
    elif len(text) > max_chars:
        head = max_chars // 2
        tail_start = len(text) - (max_chars - head)
        notice = f"[{tail_start - head} characters cut]"
        shown = f"{clean(text[:head])}\n{notice}\n{clean(text[tail_start:])}"
    else:
        shown = clean(text)
    return f"{name}:\n    {_indent(shown)}"


def render_run(run: Run, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """The whole run as text. `max_chars` limits each text block on its own.

    The recorded outcome comes last, so the reader forms a view before seeing it.
    """
    parts = [
        _field("Run ID", run.run_id),
        _field("Task", run.task_id),
        _field("Category", run.category),
        _field("Model", run.model),
        _field("Steps", None if run.steps is None else len(run.steps)),
        _field("Exit status", run.exit_status),
    ]
    for step in run.steps or ():
        parts += [
            f"\n=== Step {clean(str(step.index))} ===",
            _block("Reasoning", step.reasoning, max_chars),
            _block("Action", step.action, max_chars),
            _block("Observation", step.observation, max_chars, empty="(empty output)"),
        ]
    parts += [
        "\n=== End of run ===",
        _block("Final patch", run.final_patch, max_chars),
        _field("Recorded outcome", run.recorded_outcome),
    ]
    return "\n".join(parts)
