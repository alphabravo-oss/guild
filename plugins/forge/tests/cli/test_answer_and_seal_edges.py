"""Edge cases of what `forge answer` and `forge validate --seal` record: labels that begin one another, the tag form the
prompts ask for, the source of spec.json's values, and a seal that cannot be written."""

import json
import os
import re

import pytest

from tests.test_forge_cli import PLUGIN, answer, forge, seal, sealed, session, spec_that_passes  # noqa: F401  (session is a fixture)


def _spec_json(root, sdir):
    return json.loads((root / sdir / "spec.json").read_text())


@pytest.mark.parametrize("labels, given, position, recommended", [
    (["Shared only (Recommended)", "Spot", "Spot opt-in"], "Spot opt-in, but only in test pools", 3, False),
    (["Shared only (Recommended)", "Spot opt-in", "Spot"], "Spot opt-in, but only in test pools", 2, False),
    (["Keep (Recommended)", "Keep (Recommended) with logs"], "Keep (Recommended) with logs, daily", 2, False),
    (["Spot", "Spot opt-in (Recommended)"], "Spot, in test pools", 1, False),
])
def test_a_label_with_a_note_is_the_longest_label_that_begins_the_answer(session, labels, given, position, recommended):  # noqa: F811
    root, sdir = session
    out = answer(session, question="Which tier?", options=[{"label": l, "description": "d"} for l in labels], answer=given, nothing_settled="test")
    assert out["ok"], out
    events = [json.loads(l) for l in (root / sdir / "events.jsonl").read_text().splitlines()]
    e = [e for e in events if e["event"] == "answer"][-1]
    assert (e["options"], e["picked"], e["picked_recommended"]) == (len(labels), position, recommended)


@pytest.mark.parametrize("name", ["implicit-facts.md", "implicit-facts-no-survey.md"])
def test_the_tag_recorded_as_the_implicit_facts_prompts_give_it_is_one_the_gate_reads(session, name):  # noqa: F811
    """The gate reads `## A-NNN [TAG]`; a tag given with its brackets makes a heading with two pairs, which it skips."""
    root, sdir = session
    forms = re.findall(r'`([^`]*IMPLICIT_FACT:CATEGORY[^`]*)` in `"tags"`', (PLUGIN / "prompts" / name).read_text())
    assert len(forms) == 1, forms
    out = answer(session, question="Which runtime?", options=[{"label": "Go", "description": "1.21"}], answer="Go",
                 tags=[forms[0].replace("CATEGORY", "RUNTIME")], nothing_settled="test")
    assert out["ok"], out
    assert "\n## A-001 [IMPLICIT_FACT:RUNTIME]\n" in (root / sdir / "transcript.md").read_text()


def test_a_second_run_with_no_type_does_not_take_the_type_of_the_first(tmp_path):
    """While state.md exists it is the only source, so its empty spec_type is reported and not filled from the old file."""
    sdir = spec_that_passes(tmp_path, spec_type="MIGRATION")
    assert seal(tmp_path, sdir)["ok"] and _spec_json(tmp_path, sdir)["spec_type"] == "MIGRATION"
    assert spec_that_passes(tmp_path, spec_type="") == sdir
    out = seal(tmp_path, sdir)
    assert out["ok"] and "spec_type is empty" in out["note"] and "state.md" in out["note"]
    assert _spec_json(tmp_path, sdir) == {"feature": "demo thing", "spec_type": ""}


@pytest.mark.parametrize("name", ['close "#12" bug', '"#12" crash on save', 'say "hi" #1'])
def test_a_4_17_0_feature_name_with_unescaped_quotes_is_read_whole(tmp_path, name):
    sdir = spec_that_passes(tmp_path)
    state = tmp_path / sdir / "state.md"
    old = state.read_text()
    assert old.count('feature_name: "demo thing"') == 1
    state.write_text(old.replace('feature_name: "demo thing"', f'feature_name: "{name}"'))
    assert seal(tmp_path, sdir)["ok"]
    assert _spec_json(tmp_path, sdir)["feature"] == name


@pytest.mark.skipif(os.geteuid() == 0, reason="root writes read-only files")
def test_a_pass_whose_seal_cannot_be_written_says_sealed_false(tmp_path):
    """`ok` is the gate's result and `sealed` says whether the seal was written, as in 4.17.0."""
    sdir = spec_that_passes(tmp_path)
    assert forge(tmp_path, "appendix", "--dir", sdir)["ok"]
    spec = tmp_path / sdir / "spec.md"
    spec.chmod(0o444)
    out = seal(tmp_path, sdir)
    spec.chmod(0o644)
    assert out["ok"] is True and out["sealed"] is False and not sealed(tmp_path, sdir)
    assert _spec_json(tmp_path, sdir) == {"feature": "demo thing", "spec_type": "BUG_FIX"}
