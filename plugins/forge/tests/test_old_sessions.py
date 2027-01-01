"""A session started by an older forge keeps working after the plugin is updated.

`/forge:resume` and `/forge:amend` come from the installed plugin; the phase
files they point into were written once, when the session started, and never
change. So a pointer works only if its words stand both in the phase files of an
older session and in the ones a new session gets. `fixtures/prompts-4.17.0/`
holds 4.17.0's finalization and interview prompts as they were.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent
OLD = Path(__file__).resolve().parent / "fixtures" / "prompts-4.17.0"
PHASE_TEXTS = ("finalization.md", "interview.md")
COMMANDS = ("resume.md", "amend.md")

# The only names resume.md and amend.md may point into a phase file with.
NAMES = (
    "finalization sequence",
    "write the spec body",
    "forge appendix",
    "cold read",
    "spec review",
    "gate in code",
    "delete the state file",
    "ask only what only the user can answer",
    "verbatim transcript",
)

# A session with no version line uses more dotted labels than the four the table
# must have: its phase headings and its "back to R2" say R0 to R4 as well. The
# table lists every label such a session's files print, so that none is left to
# guess. R-pre is left out: the session's files have it once, in a comment of
# state.md that reads "the R-pre first look", and resume.md says "first look" too.
LABELS = {
    "R0": "survey",
    "R1": "synthesis",
    "R1.5": "research",
    "R1.75": "implicit facts",
    "R2": "interview",
    "R3": "spec",
    "R3.4": "cold read",
    "R3.5": "spec review",
    "R4": "validation",
}
LABEL_RE = re.compile(r"\bR(?:-pre|[0-4](?:\.\d+)?)\b(?!\.\d)")


def _command(name: str) -> str:
    return (PLUGIN / "commands" / name).read_text(encoding="utf-8")


def _old() -> str:
    return "\n".join((OLD / f).read_text(encoding="utf-8") for f in PHASE_TEXTS)


def _new() -> str:
    return "\n".join((PLUGIN / "prompts" / f).read_text(encoding="utf-8") for f in PHASE_TEXTS)


def _has(text: str, name: str) -> bool:
    """A run of whole words inside one line, whatever the letter case."""
    found = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)
    return any(found.search(line) for line in text.splitlines())


@pytest.mark.parametrize("name", NAMES)
def test_a_name_the_commands_use_is_in_old_and_new_phase_files(name):
    """AC-010, OT-007."""
    assert any(_has(_command(c), name) for c in COMMANDS), f"neither command uses {name!r}: drop it from the list"
    assert _has(_old(), name), f"{name!r} is not in 4.17.0's text, so an older session cannot be searched for it"
    assert _has(_new(), name), f"{name!r} is not in the new finalization.md or interview.md"


@pytest.mark.parametrize("command", COMMANDS)
def test_the_commands_point_only_with_names_from_the_list(command):
    """A pointer is written `the "<name>" step` or `the "<name>" rule`; each one is checked against the list."""
    used = re.findall(r'"([^"\n]+)" (?:step|rule)s?\b', _command(command))
    assert used, f"{command} has no pointer into a phase file"
    assert [u for u in used if u.lower() not in NAMES] == []


@pytest.mark.parametrize("command", COMMANDS)
def test_the_commands_point_at_no_step_or_rule_by_number(command):
    """AC-008. The command's own section headings keep their numbers; nothing points at those by number either."""
    body = "\n".join(l for l in _command(command).splitlines() if not l.startswith("#"))
    assert re.findall(r"\b(?:steps?|rules?) #?\d+", body, re.IGNORECASE) == []


@pytest.mark.parametrize("command", COMMANDS)
def test_the_commands_translate_every_label_of_an_older_session(command):
    """AC-011."""
    text = _command(command)
    rows = dict(re.findall(r"^\| `(R[\d.]+)` \| ([a-z ]+?) \|$", text, re.MULTILINE))
    assert rows == LABELS
    assert "version line" in text.lower(), "says which sessions the table is for"
    assert LABEL_RE.findall(re.sub(r"`[^`\n]*`", "", text)) == [], "a label stands outside the table"


def test_the_label_table_covers_what_4_17_0_printed():
    assert set(LABEL_RE.findall(_old())) <= set(LABELS)


@pytest.mark.parametrize("command", COMMANDS)
def test_the_commands_leave_the_removed_steps_to_the_session(command):
    """AC-043: an older session has them in its own frozen steps; the commands say nothing about them."""
    text = _command(command).lower()
    for gone in ("json spec", "spec.json", "json_path", "progress"):
        assert gone not in text, f"{command} mentions {gone!r}"


def test_the_commands_find_the_sequence_whatever_its_letter_case():
    """The fallback for a session with no finalization sequence at all must not fire on a heading in sentence case."""
    for command in COMMANDS:
        line = next(l for l in _command(command).splitlines() if "prompts/finalization.md" in l)
        assert "upper or lower case" in line, command


def test_amend_reads_the_interview_rules_before_it_applies_them():
    """FR-053."""
    text = _command("amend.md")
    assert text.index("phases/interview.md") < text.index('"ask only what only the user can answer" rule')


def test_the_sequence_has_no_step_for_the_files_code_writes():
    """AC-034."""
    text = (PLUGIN / "prompts" / "finalization.md").read_text(encoding="utf-8")
    seq = text[text.index("## Finalization sequence"):text.index("### Requirement classification")]
    assert re.findall(r"^(\d+)\. ", seq, re.MULTILINE) == [str(i) for i in range(1, 13)]
    assert "json spec" not in text.lower() and "progress" not in text.lower()
    body_step = next(l for l in seq.splitlines() if l.startswith("3. "))
    assert "source_inventory" in body_step and "destination_naming_rule" in body_step


def test_the_transcript_rule_keeps_its_number_and_the_migration_section_its_name():
    """AC-047: older references point at both."""
    text = (PLUGIN / "prompts" / "interview.md").read_text(encoding="utf-8")
    rules = re.findall(r"^#### (\d+)\. (.+)$", text, re.MULTILINE)
    assert [n for n, _ in rules] == [str(i) for i in range(1, 11)]
    assert rules[7][1].startswith("Verbatim transcript")
    assert "if spec_type is migration" in text.lower()


def _forge(root: Path, *args: str) -> dict:
    p = subprocess.run([str(PLUGIN / "scripts" / "forge"), "--root", str(root), *args], capture_output=True, text=True, timeout=60)
    return json.loads(p.stdout)


def test_the_subcommands_and_flags_4_17_0_calls_are_still_there():
    """NFR-002."""
    calls = set(re.findall(r"`forge ([a-z-]+)((?: --[a-z-]+)*)", _old()))
    assert ("validate", " --seal") in calls and ("ledger", " --thing") in calls
    for sub, flags in sorted(calls):
        p = subprocess.run([str(PLUGIN / "scripts" / "forge"), sub, "--help"], capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, f"forge {sub} is gone: {p.stderr}"
        for flag in flags.split():
            assert flag in p.stdout, f"forge {sub} no longer takes {flag}"


def test_an_answer_written_as_4_17_0_describes_is_still_recorded(tmp_path):
    """NFR-002: every key of 4.17.0's answer.json, and the tag in the heading it promised."""
    sdir = _forge(tmp_path, "init", "demo thing", "--no-survey")["dir"]
    first = {"question": "Where does per-node logic live?",
             "options": [{"label": "Agent", "description": "Per-node logic happens in the agent."}],
             "answer": "Agent", "settles": [{"thing": "per-node logic", "aspect": "place", "holds": "in the agent"}]}
    second = {"question": "And now?",
              "options": [{"label": "Operator", "description": "Per-node logic moves to the operator."}],
              "answer": "Operator", "tags": ["ARCH_INVARIANT", "IMPLICIT_FACT:DEPLOYMENT"], "label": "placement",
              "replaces": [{"id": "A-001", "words": "Per-node logic happens in the agent.", "line": "A-001.1"}],
              "settles": [{"n": 1, "thing": "per-node logic", "aspect": "place", "holds": "in the operator"}]}
    for d in (first, second):
        (tmp_path / sdir / "answer.json").write_text(json.dumps(d), encoding="utf-8")
        out = _forge(tmp_path, "answer", "--dir", sdir)
        assert out["ok"], out
    block = next(b for b in re.findall(r"```json\n(.*?)```", _old(), re.DOTALL) if '"settles"' in b)
    described = set(re.findall(r'"([a-z_]+)":', block)) - {"description", "id", "words", "line", "n", "thing", "aspect", "holds"}
    assert described == set(second), "this test must send every key 4.17.0 described"
    assert "## A-002 [ARCH_INVARIANT, IMPLICIT_FACT:DEPLOYMENT] (placement)" in (tmp_path / sdir / "transcript.md").read_text(encoding="utf-8")
