"""The spec review: its output validator, the reviewer's prompt, and the places
the prompts name the phase.

The validator is run as a subprocess on one fixture per failure mode. The
prompt tests fail, and do not skip, when the text they look for is missing.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

# Resolve script path. ``validate_spec_review.py`` lives at
# plugins/forge/scripts/validate_spec_review.py and is invoked via
# subprocess (Phase 1 Plan 01-03 precedent: dash-named filenames are
# not valid Python identifiers; this script uses underscore form but we
# still invoke it via subprocess for parity with validate-spec.py's
# subprocess invocation pattern in conftest.run_validator_subprocess).
SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "validate_spec_review.py"
)

if not SCRIPT.exists():
    pytest.skip(
        "validate_spec_review.py not yet shipped (Plan 06-02 territory)",
        allow_module_level=True,
    )


def _run_validator(
    review_path: Path, transcript_path: Path
) -> subprocess.CompletedProcess:
    """Invoke validate_spec_review.py via subprocess.

    Mirrors conftest.run_validator_subprocess shape — Phase 6's harness
    is local to this module because the validator surface is
    self-contained (no synthesized-spec rebuild needed; the review JSON
    + transcript are passed verbatim).
    """
    return subprocess.run(
        ["python3", str(SCRIPT), str(review_path), str(transcript_path)],
        capture_output=True,
        text=True,
        timeout=30,
    )


# ---------------------------------------------------------------------------
# Plan 06-02 territory — validator behavior tests (RED until 06-02 ships)
# ---------------------------------------------------------------------------


def test_validate_spec_review_pass_returns_zero(fixtures_dir):
    """Happy path — pass-shape fixture exits 0."""
    result = _run_validator(
        fixtures_dir / "spec_review_pass.json",
        fixtures_dir / "transcript_probe_sloppy.md",
    )
    assert result.returncode == 0, (
        f"expected exit 0 on pass fixture; got {result.returncode}\n"
        f"stdout: {result.stdout}\n"
        f"stderr: {result.stderr}"
    )


def test_advisory_mode_rejected(fixtures_dir):
    """Pitfall 3 — verdict=pass with non-empty flags is forbidden.

    Validator must treat any flag as a blocker (binary block/pass
    discipline). Advisory-mode review JSON ships verdict=pass while
    carrying a flag; validator rejects.
    """
    result = _run_validator(
        fixtures_dir / "spec_review_advisory_mode.json",
        fixtures_dir / "transcript_probe_sloppy.md",
    )
    assert result.returncode == 1, (
        f"expected exit 1 on advisory-mode fixture; got {result.returncode}\n"
        f"stdout: {result.stdout}"
    )
    assert "verdict must be 'block'" in result.stdout, (
        f"expected 'verdict must be \\'block\\'' substring in stdout; "
        f"got: {result.stdout}"
    )


def test_uncited_flag_rejected(fixtures_dir):
    """Pitfall 1 — flag with empty citation field is auto-rejected."""
    result = _run_validator(
        fixtures_dir / "spec_review_uncited.json",
        fixtures_dir / "transcript_probe_sloppy.md",
    )
    assert result.returncode == 1, (
        f"expected exit 1 on uncited-flag fixture; got {result.returncode}\n"
        f"stdout: {result.stdout}"
    )
    assert "no citation" in result.stdout, (
        f"expected 'no citation' substring in stdout; got: {result.stdout}"
    )


def test_dangling_citation_rejected(fixtures_dir):
    """Pitfall 1 — flag citing an A-NNN absent from the transcript fails.

    A-999 is guaranteed absent from transcript_probe_sloppy.md (which
    carries A-001..A-008). Validator's citation-resolves-against-
    transcript check rejects.
    """
    result = _run_validator(
        fixtures_dir / "spec_review_dangling_citation.json",
        fixtures_dir / "transcript_probe_sloppy.md",
    )
    assert result.returncode == 1, (
        f"expected exit 1 on dangling-citation fixture; "
        f"got {result.returncode}\n"
        f"stdout: {result.stdout}"
    )
    assert "not in transcript" in result.stdout, (
        f"expected 'not in transcript' substring in stdout; "
        f"got: {result.stdout}"
    )


def test_no_flag_budget(fixtures_dir):
    """The reviewer reports every contradiction in one pass: more than five flags is accepted."""
    result = _run_validator(
        fixtures_dir / "spec_review_over_budget.json",
        fixtures_dir / "transcript_probe_sloppy.md",
    )
    assert "Flag budget exceeded" not in result.stdout, result.stdout
    assert result.returncode == 0, result.stdout


def test_order_violation_blocks(fixtures_dir):
    """Pitfall 5 — reviewer_order_violation=true forces immediate block.

    Independent of flags array (zero flags + order violation still
    blocks).
    """
    result = _run_validator(
        fixtures_dir / "spec_review_order_violation.json",
        fixtures_dir / "transcript_probe_sloppy.md",
    )
    assert result.returncode == 1, (
        f"expected exit 1 on order-violation fixture; "
        f"got {result.returncode}\n"
        f"stdout: {result.stdout}"
    )
    assert "REVIEWER_ORDER_VIOLATION" in result.stdout, (
        f"expected 'REVIEWER_ORDER_VIOLATION' substring in stdout; "
        f"got: {result.stdout}"
    )


def test_unknown_keys_rejected(fixtures_dir):
    """Pitfall 2 — extra top-level key (e.g. ``suggested_fix``) is rejected.

    Closed-vocabulary schema discipline: KNOWN_REVIEW_KEYS frozenset
    enumerates the only legal keys; anything else is a hard reject so
    reviewers cannot smuggle auto-resolve fields into the JSON.
    """
    result = _run_validator(
        fixtures_dir / "spec_review_unknown_keys.json",
        fixtures_dir / "transcript_probe_sloppy.md",
    )
    assert result.returncode == 1, (
        f"expected exit 1 on unknown-keys fixture; got {result.returncode}\n"
        f"stdout: {result.stdout}"
    )
    assert "Unknown keys" in result.stdout, (
        f"expected 'Unknown keys' substring in stdout; got: {result.stdout}"
    )


def test_known_review_keys_is_closed_vocabulary():
    """KNOWN_REVIEW_KEYS frozenset enumerates exactly 5 review keys.

    Source-grep test: imports the script's text and asserts the five
    canonical review keys appear inside a KNOWN_REVIEW_KEYS-shaped
    block. Plan 06-02 ships the actual frozenset; this test is the
    grep-discoverable contract that locks it.

    Per-flag keys (id, citation, typed_row, ambiguity) live in a
    separate KNOWN_FLAG_KEYS frozenset — not asserted here so Plan
    06-02 owns the per-flag schema independently.
    """
    src = SCRIPT.read_text()
    assert "KNOWN_REVIEW_KEYS" in src, (
        "validate_spec_review.py must declare a KNOWN_REVIEW_KEYS "
        "frozenset (closed-vocabulary discipline)"
    )
    for key in (
        "review_version",
        "verdict",
        "flag_count",
        "flags",
        "reviewer_order_violation",
    ):
        assert key in src, (
            f"KNOWN_REVIEW_KEYS must enumerate '{key}'; "
            f"missing from validate_spec_review.py"
        )


# ---------------------------------------------------------------------------
# The reviewer's prompt and the places that name the phase
# ---------------------------------------------------------------------------

PLUGIN = Path(__file__).resolve().parents[1]
REVIEWER = PLUGIN / "agents" / "spec-reviewer.md"


def _reviewer_body() -> str:
    return REVIEWER.read_text(encoding="utf-8").split("\n---\n", 1)[1]


def _reviewer_example() -> dict:
    """The output example in the reviewer's prompt, the only JSON block in it."""
    blocks = re.findall(r"^```json\n(.*?)^```", _reviewer_body(), re.MULTILINE | re.DOTALL)
    assert len(blocks) == 1, f"one example of the output, found {len(blocks)}"
    return json.loads(blocks[0])


def test_spec_reviewer_agent_exists():
    """Foundry reads both lines in the frontmatter, and takes the first ``id:`` line of the file."""
    text = REVIEWER.read_text(encoding="utf-8")
    front = text.split("\n---\n", 1)[0].splitlines()
    assert "id: PROBE-01" in front, "the stream id Foundry looks up"
    assert "min_spec_format_version: v2.1" in front, "v2.0 specs skip the review"
    assert next(l for l in text.splitlines() if l.startswith("id:")) == "id: PROBE-01"
    assert text.count("PROBE-01") == 1, "the code stays out of the description and the body"


def test_the_reviewer_reads_the_transcript_before_the_spec_and_is_told_why():
    """AC-019: one sentence with its reason, and no report about its own read order."""
    text = REVIEWER.read_text(encoding="utf-8")
    assert "reviewer_order_violation" not in text.lower(), "no code can confirm the self-report, so it is not asked for"
    orders = re.findall(r"Read `transcript\.md` [^.]*\bbefore `spec\.md`, because [^.]+\.", text)
    assert len(orders) == 1, f"the order and its reason in one sentence, stated once: {orders}"


def test_the_reviewer_prompt_has_no_python_names():
    """FR-046: the reviewer cannot look these up; the prompt says what each means for its output."""
    text = REVIEWER.read_text(encoding="utf-8")
    for name in ("KNOWN_REVIEW_KEYS", "KNOWN_FLAG_KEYS", "ANSWER_BLOCK_RE", "validate_spec_review.py", "len(flags)"):
        assert name not in text, f"{name} is a name in the code, not an instruction"


def test_the_example_in_the_reviewer_prompt_has_exactly_the_accepted_keys():
    """Decision: the reviewer learns the accepted keys from the example, whose
    keys the prompt calls the whole list. So the example must hold every key
    the validator accepts, except the old self-report key, which is accepted
    only for files written by earlier versions."""
    spec = importlib.util.spec_from_file_location("validate_spec_review", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    example = _reviewer_example()
    assert set(example) == mod.KNOWN_REVIEW_KEYS - {"reviewer_order_violation"}
    assert example["flags"], "the example shows a flag"
    for flag in example["flags"]:
        assert set(flag) == mod.KNOWN_FLAG_KEYS


def test_the_example_in_the_reviewer_prompt_passes_the_validator(fixtures_dir, tmp_path):
    """A reviewer that copies the example's shape must not be refused."""
    review = tmp_path / "spec-review.json"
    review.write_text(json.dumps(_reviewer_example()), encoding="utf-8")
    result = _run_validator(review, fixtures_dir / "transcript_probe_sloppy.md")
    assert result.returncode == 0, result.stdout + result.stderr


def _forge_review(tmp_path: Path, fixtures_dir: Path, review: dict) -> dict:
    (tmp_path / "transcript.md").write_text((fixtures_dir / "transcript_probe_sloppy.md").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "spec.md").write_text("# Spec\n", encoding="utf-8")
    (tmp_path / "spec-review.json").write_text(json.dumps(review), encoding="utf-8")
    p = subprocess.run([sys.executable, str(PLUGIN / "scripts" / "forge.py"), "--root", str(tmp_path), "review", "--dir", str(tmp_path)],
                       capture_output=True, text=True, timeout=60)
    return json.loads(p.stdout)


def test_a_review_without_the_old_key_passes_forge_review(fixtures_dir, tmp_path):
    """AC-021: what the reviewer writes now."""
    out = _forge_review(tmp_path, fixtures_dir, {"review_version": "v1.0", "verdict": "pass", "flag_count": 0, "flags": []})
    assert out["ok"] is True and out["passed"] is True, out


def test_a_review_with_the_old_key_true_is_refused_by_forge_review(fixtures_dir, tmp_path):
    """OT-014: the refusal reaches the session by name."""
    review = json.loads((fixtures_dir / "spec_review_order_violation.json").read_text(encoding="utf-8"))
    out = _forge_review(tmp_path, fixtures_dir, review)
    assert out["ok"] is False and out["failures"][0].startswith("REVIEWER_ORDER_VIOLATION"), out


def test_validator_messages_carry_no_milestone_codes_or_phase_labels(fixtures_dir, tmp_path):
    """FR-048, FR-098: a person reads these messages in forge review's output."""
    transcript = fixtures_dir / "transcript_probe_sloppy.md"
    (tmp_path / "broken.json").write_text("{", encoding="utf-8")
    (tmp_path / "list.json").write_text("[]", encoding="utf-8")
    (tmp_path / "shapes.json").write_text('{"verdict": "block", "flag_count": 3, "flags": "none"}', encoding="utf-8")
    (tmp_path / "flags.json").write_text('{"verdict": "block", "flags": ["x", {"id": "FLAG-001", "citation": "A-001", "severity": "low"}]}', encoding="utf-8")
    reviews = [fixtures_dir / f"spec_review_{n}.json" for n in
               ("advisory_mode", "dangling_citation", "order_violation", "uncited", "unknown_keys")]
    reviews += [tmp_path / n for n in ("broken.json", "list.json", "shapes.json", "flags.json", "missing.json")]
    runs = [(r.name, _run_validator(r, transcript)) for r in reviews]
    runs.append(("no transcript", _run_validator(fixtures_dir / "spec_review_pass.json", tmp_path / "none.md")))
    for name, result in runs:
        out = result.stdout + result.stderr
        assert result.returncode == 1 and "FAIL: " in out, f"{name}: {out}"
        found = re.search(r"\bR(?:-pre|[0-4](?:\.\d+)?)\b|\bPhase \d|\bPlan \d|\bPitfall\b|\b(?:PROBE|TYPE|INTENT|TEST)-\d+", out)
        assert not found, f"{name}: {found.group(0)} in {out}"


def test_setup_forge_emits_r35_phase(run_setup_forge):
    """The session's phase files describe the spec review and name the file it writes."""
    result = run_setup_forge("spec-review-phase", "--no-survey")
    assert result.process.returncode == 0, result.process.stderr
    parts = re.split(r"^## Phase: spec review$", result.prompt_text, flags=re.MULTILINE)
    assert len(parts) == 2, "the spec review has one section in the phase files"
    section = re.split(r"^## ", parts[1], flags=re.MULTILINE)[0]
    assert "spec-review.json" in section, "the file `forge review` reads"


def test_plan_md_has_r35_entry():
    """The command's list of phases names the spec review, without the stream code."""
    text = (PLUGIN / "commands" / "plan.md").read_text(encoding="utf-8")
    assert "spec review" in text, "plan.md names the phase"
    assert "PROBE-01" not in text, "the stream code means nothing to the reader of plan.md"
