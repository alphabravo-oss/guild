"""The statement cell of a Global Invariants row that no bullet repeats.

Such a row is the only place the spec states the invariant, so it is held to
what a bullet is held to: it says something, and what it says is the decision,
not only the label of the option the user picked.
"""

from __future__ import annotations

import re
import subprocess
import sys

import pytest

from tests.conftest import VALIDATE_SPEC, _build_synthesized_spec

LABEL = "In the dispatcher"
DESCRIPTION = "The operator stays generic and the dispatcher knows the agent types."

TRANSCRIPT = f"""# Interview transcript: a placement rule picked from options

## Q-001
**Question:** Where should the dispatch logic live?
**Options presented:**
- {LABEL} — {DESCRIPTION}
- In the operator — The operator imports every agent package.

## A-001 [ARCH_INVARIANT]
{LABEL}

## Q-002
**Question:** Which runtime?

## A-002 [IMPLICIT_FACT:RUNTIME]
Python 3.13

## Q-003
**Question:** Anything else?

## A-003
Nothing else for now.
"""


def _row(statement, gi="GI-001"):
    return f"| {gi} | {statement} | operator package | Importing an agent package | [from A-001] |\n"


def _validate(tmp_path, rows, bullet=""):
    """Validate a v2.1 spec with these Global Invariants rows and this bullet."""
    spec = _build_synthesized_spec(TRANSCRIPT, with_typed_tables=True)
    spec = spec.replace("spec_format_version: v2.0", "spec_format_version: v2.1")
    spec, bullets = re.subn(r"^- \*\*GI-001\*\*.*\n", lambda m: bullet, spec, flags=re.MULTILINE)
    spec, replaced = re.subn(r"^\| GI-001 \|.*\n", lambda m: rows, spec, flags=re.MULTILINE)
    assert (bullets, replaced) == (1, 1)
    (tmp_path / "spec.md").write_text(spec, encoding="utf-8")
    (tmp_path / "transcript.md").write_text(TRANSCRIPT, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(VALIDATE_SPEC), str(tmp_path / "spec.md"), str(tmp_path / "transcript.md")],
        capture_output=True, text=True, timeout=30,
    )
    return result.returncode, result.stdout


def test_a_row_that_holds_only_the_picked_label_is_refused(tmp_path):
    code, out = _validate(tmp_path, _row(LABEL))
    assert code == 1 and "LOCKED_QUOTE_IS_LABEL: GI-001" in out, out


@pytest.mark.parametrize("statement", ["", "—"])
def test_a_row_with_no_statement_is_refused(tmp_path, statement):
    code, out = _validate(tmp_path, _row(statement))
    assert code == 1 and "LOCKED_NO_QUOTE: GI-001" in out, out


def test_every_row_is_checked_not_only_the_first(tmp_path):
    code, out = _validate(tmp_path, _row(DESCRIPTION) + _row(LABEL, "**GI-002**"))
    assert code == 1 and "LOCKED_QUOTE_IS_LABEL: GI-002" in out and "GI-001" not in out, out


def test_a_row_that_quotes_the_picked_options_description_passes(tmp_path):
    code, out = _validate(tmp_path, _row(DESCRIPTION))
    assert code == 0, out


@pytest.mark.parametrize("statement", [LABEL, ""])
def test_a_row_whose_bullet_states_the_invariant_still_passes(tmp_path, statement):
    """Specs written before the row counted as an entry have both."""
    code, out = _validate(tmp_path, _row(statement), f'- **GI-001** [from A-001]: "{DESCRIPTION}"\n')
    assert code == 0, out
