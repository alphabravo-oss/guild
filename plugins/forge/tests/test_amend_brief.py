"""amend-brief.py: what a finished build left for the spec's author."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def make(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    sess = tmp_path / "forge-specs" / "feat"
    sess.mkdir(parents=True)
    (sess / "spec.md").write_text("- **FR-001** a\n- **FR-002** b\n- **FR-003** c\n")
    (sess / "transcript.md").write_text("## Q-001\nq\n\n## A-001\na\n\n## Q-002\nq\n\n## A-002\na\n")
    run = tmp_path / "trowel-archive" / "feat-20260102-030405"
    run.mkdir(parents=True)
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "PATH": __import__("os").environ["PATH"]}
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-q", "--allow-empty", "-m", "base"], check=True, env=env)
    base = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    (run / "state.json").write_text(json.dumps({"run": run.name, "spec": str(sess / "spec.md"), "branch": "trowel/" + run.name, "base_commit": base}))
    (run / "spec-index.json").write_text(json.dumps({"clauses": {"FR-001": "- **FR-001** a", "FR-002": "- **FR-002** b", "FR-003": "- **FR-003** c"},
                                                     "manual_steps": ""}))
    (run / "report.json").write_text(json.dumps({
        "run": run.name, "head": "0" * 40, "counts": {"MET": 1, "NOT MET": 2, "NOT CHECKED": 0}, "rounds": 3, "total": "1h",
        "requirements": [{"id": "FR-001", "status": "MET", "gaps": []},
                         {"id": "FR-002", "status": "NOT MET", "gaps": ["G-001"], "verdict": {"evidence": "missing"}},
                         {"id": "FR-003", "status": "NOT MET", "gaps": ["G-002"], "verdict": {"evidence": "half done"}}],
        "gaps": [{"id": "G-001", "status": "open", "title": "needs an admin", "requirement_ids": ["FR-002"], "evidence": "still open"},
                 {"id": "G-002", "status": "open", "title": "not finished", "requirement_ids": ["FR-003"]}],
        "failures": [{"id": "V3-1", "kind": "integration", "title": "the integration check `make e2e` fails (exit 2)", "detail": "boom"}],
        "needs_call": [{"item": "G-001", "outcome": "blocked", "note": "only the administrator can", "parked_in": 2}]}))
    return run


def test_brief_separates_decisions_from_unfinished_work(tmp_path):
    run = make(tmp_path)
    out = tmp_path / "b.json"
    r = subprocess.run([sys.executable, str(SCRIPTS / "amend-brief.py"), "--root", str(tmp_path), "--json", str(out)], capture_output=True, text=True)
    assert r.returncode == 0 and "1 items need a call; 1 unmet requirements wait only on those, 1 have work left; 1 checks still fail" in r.stdout
    b = json.loads(out.read_text())
    assert b["run"] == run.name and b["next_question"] == 3
    call = b["needs_call"][0]
    assert call["about"] == "gap" and call["parked_in_round"] == 2 and call["clauses"] == {"FR-002": "- **FR-002** b"}
    waits = {x["id"]: x["waits_on_a_decision"] for x in b["not_met"]}
    assert waits == {"FR-002": True, "FR-003": False}
    assert b["failing_checks"][0]["in_needs_call"] is False


def test_no_run_is_not_an_error(tmp_path):
    r = subprocess.run([sys.executable, str(SCRIPTS / "amend-brief.py"), "--root", str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.startswith("Nothing to amend")


def test_handoff_for_a_continued_build_says_where_the_code_is(tmp_path):
    run = make(tmp_path)
    spec = tmp_path / "forge-specs" / "feat" / "spec.md"
    r = subprocess.run([sys.executable, str(SCRIPTS / "build-handoff.py"), str(spec), "--root", str(tmp_path), "--continue-from", run.name],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert f"This continues `{run.name}`, but its branch" in r.stdout  # the fixture's branch was never made
    assert "it ended with 1 failing: the integration check `make e2e` fails" in r.stdout
    assert f"/trowel:build forge-specs/feat/spec.md --after {run.name}" in r.stdout
