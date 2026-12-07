"""build-handoff.py: the commands forge hands over at the end of a run."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "build-handoff.py"


def run(tmp_path, body, size=None, trowel=None, foundry=None):
    spec = tmp_path / "forge-specs" / "feat" / "spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text(body)
    (spec.parent / "spec.json").write_text(json.dumps({"feature": "Feat: one; `two`", "spec_type": "GREENFIELD"}))
    sj = tmp_path / "size.json"
    sj.write_text(json.dumps(size or {"requirements": 5, "new": 125, "fits": True, "budget": {"new": 1500}}))
    for name, (state, report) in (trowel or {}).items():
        d = tmp_path / "trowel-archive" / name
        d.mkdir(parents=True)
        (d / "state.json").write_text(json.dumps(state))
        if report:
            (d / "report.json").write_text(json.dumps(report))
    for name, state in (foundry or {}).items():
        d = tmp_path / "foundry-archive" / name
        d.mkdir(parents=True)
        (d / "state.json").write_text(json.dumps(state))
    r = subprocess.run([sys.executable, str(SCRIPT), str(spec), "--root", str(tmp_path), "--size-json", str(sj)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_small_spec_gets_plain_commands(tmp_path):
    out = run(tmp_path, "## Functional Requirements\n- **FR-001** edits `cmd/app/main.go`\n")
    assert "/trowel:build forge-specs/feat/spec.md\n" in out
    assert '/foundry:start "Feat one two" --spec forge-specs/feat/spec.md --no-ui\n' in out


def test_over_budget_spec_raises_the_agent_cap_from_history(tmp_path):
    big = {"requirements": 120, "new": 3000, "fits": False, "budget": {"new": 1500}}
    hist = {"old-20260101-000000": ({"run": "old-20260101-000000", "spec": "x.md", "steps_done": ["init", "report"],
                                     "plan": {"mode": "split", "slices": {"a": {}, "b": {}}}, "max_rounds": 2, "max_agents": 60},
                                    {"agents": {"total": 95, "invocations": 1}, "counts": {"MET": 9, "NOT MET": 1}, "rounds": 2, "total": "1h"})}
    out = run(tmp_path, "- **FR-001** x\n", size=big, trowel=hist)
    assert "/trowel:build forge-specs/feat/spec.md --max-agents 150\n" in out
    assert "95 (old-20260101-000000, 2 slices)" in out


def test_stopped_run_of_the_same_spec_is_offered_for_resume(tmp_path):
    spec = str(tmp_path / "forge-specs" / "feat" / "spec.md")
    hist = {"feat-20260102-000000": ({"run": "feat-20260102-000000", "spec": spec, "steps_done": ["init", "preflight"]}, None)}
    out = run(tmp_path, "- **FR-001** x\n", trowel=hist)
    assert "/trowel:build --resume feat-20260102-000000\n" in out


def test_foundry_flags_come_from_the_spec_and_the_last_run(tmp_path):
    f = {"r1": {"spec_path": "other.md", "max_cycles": 4, "temper": True, "nyquist": False, "ended_at": "t",
                "started_at": "2026-01-01", "cycle": 2, "total_duration": "2h"}}
    out = run(tmp_path, "- **FR-001** change `web/src/page.tsx`, served at http://localhost:5173/app\n", foundry=f)
    line = [ln for ln in out.splitlines() if ln.startswith("/foundry:start")][0]
    assert "--url http://localhost:5173/app" in line and "--max-cycles 4" in line and "--temper" in line
    assert "--no-ui" not in line and "--nyquist" not in line
