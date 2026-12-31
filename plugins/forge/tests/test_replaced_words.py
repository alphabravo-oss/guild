"""Words a later answer replaced must not stay in the spec.

A user who accepts blocks of defaults does not reread the earlier blocks, so a
later answer can change an earlier one. The transcript records that with a
`**Replaces:** A-NNN — "words"` line under the later answer, and the validator
refuses a spec whose body still carries the replaced words.
"""

from __future__ import annotations

from .test_option_pick_quotes import TRANSCRIPT, _run as _run_base, SPEC  # noqa: F401
from . import test_option_pick_quotes as base

OLD = "switch on gives the teaser to visitors and lifecycle-off customers"


def _run(tmp_path, monkeypatch, quote, replaces):
    monkeypatch.setattr(base, "TRANSCRIPT", TRANSCRIPT + "\n" + replaces + "\n")
    return _run_base(tmp_path, quote)


def test_replaced_words_still_in_the_spec_are_refused(tmp_path, monkeypatch):
    code, out = _run(tmp_path, monkeypatch, f'"{OLD}"', f'**Replaces:** A-001 — "{OLD}"')
    assert code != 0 and "REPLACED_WORDS_IN_SPEC" in out, out


def test_a_spec_without_the_replaced_words_passes_the_check(tmp_path, monkeypatch):
    code, out = _run(tmp_path, monkeypatch, '"switch off gives Supported"', f'**Replaces:** A-001 — "{OLD}"')
    assert "REPLACE" not in out, out


def test_replaced_words_must_be_the_earlier_answers_own(tmp_path, monkeypatch):
    code, out = _run(tmp_path, monkeypatch, '"switch off gives Supported"',
                     '**Replaces:** A-001 — "the teaser is hidden from everyone always"')
    assert code != 0 and "REPLACES_NOT_FOUND" in out, out


def test_a_replacement_names_a_real_answer_and_a_whole_clause(tmp_path, monkeypatch):
    code, out = _run(tmp_path, monkeypatch, '"switch off gives Supported"',
                     '**Replaces:** A-099 — "switch on gives the teaser to visitors"\n'
                     '**Replaces:** A-001 — "switch on"')
    assert "REPLACES_UNKNOWN_ANSWER" in out and "REPLACES_TOO_SHORT" in out, out


def test_no_replaces_line_changes_nothing(tmp_path):
    code, out = _run_base(tmp_path, f'"{OLD}"')
    assert "REPLACE" not in out, out


def test_the_interview_checks_defaults_against_earlier_answers(run_setup_forge):
    prompt_text = run_setup_forge("defaults-demo").prompt_text
    assert "A default never changes an earlier answer." in prompt_text
    assert "**Replaces:** A-009" in prompt_text
    assert "two lines about the same thing that cannot both hold" in prompt_text


def test_the_interview_keeps_a_ledger_and_writes_sentences_that_cannot_collide(run_setup_forge):
    result = run_setup_forge("ledger-demo")
    prompt_text = result.prompt_text
    assert "Code keeps a ledger of what is settled." in prompt_text
    assert "One decision per sentence." in prompt_text
    assert "Look each sentence up in the ledger before you send it." in prompt_text
    assert "\\`" not in prompt_text.split("#### 4. ASK ONLY")[1].split("#### 6.")[0]
