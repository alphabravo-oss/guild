"""setup-forge.sh prints R0 and R1 and writes the later phases to files it names."""


def test_later_phases_are_in_files_the_prompt_names(run_setup_forge, tmp_path):
    result = run_setup_forge("phase-demo")
    assert result.process.returncode == 0, result.process.stderr
    out = result.process.stdout
    phases = {f.name: f.read_text() for f in tmp_path.glob("**/phases/*.md")}
    assert sorted(phases) == ["interview.md", "research.md", "spec.md"]
    for name in phases:
        assert f"phases/{name}" in out, f"the prompt never tells the run to read {name}"
    assert "## PHASE R0" in out and "## PHASE R1:" in out
    for later in ("## PHASE R1.5", "## PHASE R2", "## PHASE R3", "## PHASE R4"):
        assert later not in out, f"{later} is printed up front again"
    assert "## PHASE R1.5" in phases["research.md"] and "## PHASE R1.75" in phases["research.md"]
    assert "## PHASE R2" in phases["interview.md"]
    for part in ("## PHASE R3:", "## PHASE R3.5", "## PHASE R4", "JSON SPEC FORMAT"):
        assert part in phases["spec.md"]
    assert len(out) < 20_000, "the up-front prompt has grown back"


def test_the_state_file_keeps_the_prompt_that_names_the_phase_files(run_setup_forge, tmp_path):
    run_setup_forge("phase-demo")
    state = next(tmp_path.glob("**/state.md")).read_text()
    assert "phases/interview.md" in state and "## PHASE R2" not in state


def test_a_no_survey_run_still_gets_every_phase_file(run_setup_forge, tmp_path):
    result = run_setup_forge("phase-demo", "--no-survey")
    assert result.process.returncode == 0, result.process.stderr
    assert sorted(f.name for f in tmp_path.glob("**/phases/*.md")) == ["interview.md", "research.md", "spec.md"]
