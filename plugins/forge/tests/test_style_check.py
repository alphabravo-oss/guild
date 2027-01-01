"""What the checker in test_style.py lets through and what it fails, where a name or an emphasis mark is involved.

These cases stand apart from test_style.py because the checker itself lives there: run against an older copy of
that file, they show what it missed.
"""

import pytest

from .test_style import problems


@pytest.mark.parametrize("title", [
    "Researcher Agent", "How to Write the code", "How to read the Code", "The Task at hand", "What to Read and Write",
    "INPUT/OUTPUT", "The RULES2",
])
def test_an_ordinary_word_or_capitals_taken_for_a_name_fails(title: str) -> None:
    assert len(problems("prompts/a.md", f"## {title}\n")) == 1


@pytest.mark.parametrize("title", [
    "What Claude Code loads", "When to call `Write`", "Look with Read, Grep or Bash", "The API/CLI split over HTTP/2",
    "Open 24/7", "What prompts/spec.md holds",
])
def test_a_word_used_as_a_name_passes(title: str) -> None:
    assert problems("prompts/a.md", f"## {title}\n") == []


@pytest.mark.parametrize("title", [
    "What a LOW finding becomes", "HIGH, MEDIUM and LOW", "HIGH/MEDIUM/LOW", "Update the README",
])
def test_a_confidence_level_or_readme_in_a_heading_passes(title: str) -> None:
    assert problems("prompts/a.md", f"## {title}\n") == []


def test_a_word_in_capitals_beside_a_confidence_level_fails() -> None:
    found = problems("prompts/a.md", "## LOW CONFIDENCE\n")
    assert len(found) == 1 and "'CONFIDENCE'" in found[0]


@pytest.mark.parametrize("text, what", [
    ("The builder __MUST__ read it.", "MUST in capitals"), ("It is _NEVER_ skipped.", "NEVER in capitals"),
    ("Runs at _R3.5_.", "label R3.5"), ("The reviewer __PROBE-01__ reads it.", "code PROBE-01"),
])
def test_underscore_emphasis_hides_nothing(text: str, what: str) -> None:
    found = problems("prompts/a.md", text)
    assert len(found) == 1 and what in found[0]


def test_an_underscore_inside_a_name_keeps_it_whole() -> None:
    names = "NOT_VERBATIM, SURVEY_ONLY_REQUIREMENT, R0_SURVEY, R1_5_RESEARCH, __NOT_VERBATIM__, READ_ONLY, NFR3"
    assert problems("prompts/a.md", f"The names {names} pass.") == []


@pytest.mark.parametrize("text, label", [
    ("The post-R3.5 re-check.", "R3.5"), ("A pre-R2 look.", "R2"), ("The non-R4 files.", "R4"),
])
def test_a_phase_label_behind_a_hyphen_fails(text: str, label: str) -> None:
    found = problems("prompts/a.md", text)
    assert len(found) == 1 and f"the phase label {label} outside" in found[0]
