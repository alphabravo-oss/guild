"""session.py prints the survey and synthesis phases and writes the later phases to files it names."""

import json
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent


def test_later_phases_are_in_files_the_prompt_names(run_setup_forge, tmp_path):
    result = run_setup_forge("phase-demo")
    assert result.process.returncode == 0, result.process.stderr
    out = result.process.stdout
    phases = {f.name: f.read_text() for f in tmp_path.glob("**/phases/*.md")}
    assert sorted(phases) == ["interview.md", "research.md", "spec.md"]
    for name in phases:
        assert f"phases/{name}" in out, f"the prompt never tells the run to read {name}"
    assert "## Phase: survey" in out and "## Phase: synthesis" in out
    for later in ("## Phase: research", "## Phase: implicit facts", "## Phase: interview", "## Phase: spec", "## Phase: validation"):
        assert later not in out, f"{later} is printed up front again"
    assert "## Phase: research" in phases["research.md"] and "## Phase: implicit facts" in phases["research.md"]
    assert "## Phase: interview" in phases["interview.md"]
    for part in ("## Finalization sequence", "## Phase: spec\n", "## Phase: spec review", "## Phase: validation"):
        assert part in phases["spec.md"]
    assert "json spec format" not in phases["spec.md"].lower(), "code writes spec.json, so the format is not in the prompt"
    assert len(out) < 20_000, "the up-front prompt has grown back"


def test_the_state_file_keeps_the_prompt_that_names_the_phase_files(run_setup_forge, tmp_path):
    run_setup_forge("phase-demo")
    state = next(tmp_path.glob("**/state.md")).read_text()
    assert "phases/interview.md" in state and "## Phase: survey" in state and "## Phase: interview" not in state


def test_a_no_survey_run_still_gets_every_phase_file(run_setup_forge, tmp_path):
    result = run_setup_forge("phase-demo", "--no-survey")
    assert result.process.returncode == 0, result.process.stderr
    assert sorted(f.name for f in tmp_path.glob("**/phases/*.md")) == ["interview.md", "research.md", "spec.md"]


@pytest.mark.parametrize("args", [(), ("--no-survey",)])
def test_each_phase_file_opens_with_the_forge_version(run_setup_forge, tmp_path, args):
    """AC-009"""
    run_setup_forge("phase-demo", *args)
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
    files = list(tmp_path.glob("**/phases/*.md"))
    assert len(files) == 3
    for f in files:
        assert f.read_text().split("\n")[0] == f"<!-- forge {version} -->", f.name
