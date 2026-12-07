"""A Locked requirement whose answer was an option pick.

AskUserQuestion returns the label of the option the user picked ("As the card
says"), so a Locked item that quotes the answer quotes a label, and the
decision itself sits in the option's description in the Q-NNN block. The
validator accepts a quote of that description as verbatim for the answer that
picked it, and refuses a Locked item that quotes the label alone.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

VALIDATOR = Path(__file__).resolve().parent.parent / "scripts" / "validate-spec.py"

SPEC = """---
spec_format_version: v2.0
feature: option-pick
created: 2026-12-07
---

# Spec: option-pick

## Problem Statement

- The teaser needs a rule for who sees it [from A-001].

## Functional Requirements

### Locked

- **FR-001** [from A-001]: {quote}

## Global Invariants

- None — the user gave no explicit placement constraints.

## Appendix: Interview Transcript

Supplied by the test harness.
"""

TRANSCRIPT = """# Interview Transcript

## Q-001
**Question:** Who sees the lifecycle teaser? Unless you object I will also keep the cache headers the route sends today.
**Options presented:**
- Build the card's assumption — switch on gives the teaser to visitors and lifecycle-off customers, switch off gives Supported
- Everyone — the teaser shows for every reader

## A-001
{answer}

## Q-002
**Question:** Which runtime?
**Options presented:**
- Go 1.25

## A-002 [IMPLICIT_FACT:RUNTIME]
Go 1.25

## Q-003
**Question:** Anything else?
**Options presented:**
- No

## A-003
We deploy with "make ship" on Fridays
"""


def _run(tmp_path, quote, answer="Build the card's assumption"):
    # The shared run_validator_subprocess fixture replaces the spec it is given
    # with a synthesized one, so these tests call the validator themselves.
    transcript_text = TRANSCRIPT.format(answer=answer)
    spec = tmp_path / "spec.md"
    transcript = tmp_path / "transcript.md"
    spec.write_text(SPEC.format(quote=quote) + "\n" + transcript_text, encoding="utf-8")
    transcript.write_text(transcript_text, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(VALIDATOR), str(spec), str(transcript)],
        capture_output=True, text=True, check=False,
    )
    return result.returncode, result.stdout + result.stderr


def test_quote_of_the_picked_options_description_is_verbatim(tmp_path):
    code, out = _run(
        tmp_path,
        '"switch on gives the teaser to visitors and lifecycle-off customers, switch off gives Supported"',
    )
    assert "NOT_VERBATIM" not in out and "LOCKED_QUOTE_IS_LABEL" not in out, out


def test_quote_of_the_label_alone_is_refused(tmp_path):
    code, out = _run(tmp_path, '"Build the card\'s assumption"')
    assert code != 0 and "LOCKED_QUOTE_IS_LABEL: FR-001" in out, out


def test_quote_of_an_option_the_user_did_not_pick_is_refused(tmp_path):
    code, out = _run(tmp_path, '"the teaser shows for every reader"')
    assert code != 0 and "NOT_VERBATIM: FR-001" in out, out


def test_quote_of_the_question_is_verbatim_once_an_option_was_picked(tmp_path):
    code, out = _run(tmp_path, '"keep the cache headers the route sends today"')
    assert "NOT_VERBATIM" not in out and "LOCKED_QUOTE_IS_LABEL" not in out, out


def test_question_text_is_not_quotable_for_an_answer_in_the_users_own_words(tmp_path):
    code, out = _run(
        tmp_path,
        '"keep the cache headers the route sends today"',
        answer="Only signed-in customers, and drop the cache headers",
    )
    assert code != 0 and "NOT_VERBATIM: FR-001" in out, out
