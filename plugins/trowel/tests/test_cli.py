import json
import os
import subprocess
import sys

from conftest import MAKEFILE, PLUGIN, git, j, single_plan, write

from common import head, load_state, write_json


def test_args_names_the_run_and_checks_flags(repo):
    r = j(repo, "args", "spec.md", "--max-rounds", "1")
    assert r["ok"] and r["args"]["run"].startswith("proj-") and r["args"]["max_rounds"] == 1
    assert r["args"]["max_agents"] == 60 and r["args"]["plugin_root"] == str(PLUGIN)
    assert j(repo, "args", "--resume", "r9")["args"]["run"] == "r9"
    assert "--max-rounds must be 0 or more" in j(repo, "args", "spec.md", "--max-rounds", "-1")["stop"]
    assert "--max-agents must be at least 4" in j(repo, "args", "spec.md", "--max-agents", "3")["stop"]
    assert "no spec at" in j(repo, "args", "nope.md")["stop"]


def test_init_measures_plans_single_and_runs_preflight(repo):
    r = j(repo, "init", "--spec", "spec.md", "--run", "r1", "--max-rounds", "3")
    assert r["ok"] and not r["blocked"] and r["branch"] == "trowel/r1" and r["ids"] == 3 and r["seal"] == "unsealed"
    assert r["mode"] == "single" and r["measure"]["fits"] and not r["finder"]
    assert [x["what"] for x in r["preflight"]] == ["the build at the base commit"]
    st = load_state(repo / "trowel-archive" / "r1")
    assert {"init", "preflight", "plan"} <= set(st["steps_done"])
    assert st["plan"]["slices"]["all"]["owns_all"] and st["max_rounds"] == 3
    assert git(repo, "status", "--porcelain") == ""  # the archive ignores itself
    again = j(repo, "init", "--spec", "spec.md", "--run", "r1", "--no-branch")
    assert not again["ok"] and "--resume r1" in again["stop"]


def test_init_keeps_the_interview_transcript_out_of_the_spec_the_agents_read(repo):
    spec = (repo / "spec.md").read_text(encoding="utf-8")
    appendix = "## Appendix: Interview Transcript\n\n## Q-001\nWhich one?\n\n## A-001\nthe first\n"
    write(repo, "spec.md", spec.rstrip("\n") + "\n\n" + appendix)
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "transcript")
    r = j(repo, "init", "--spec", "spec.md", "--run", "t1")
    assert r["ok"] and r["ids"] == 3
    rdir = repo / "trowel-archive" / "t1"
    stored = (rdir / "spec.md").read_text(encoding="utf-8")
    assert "Appendix: Interview Transcript" not in stored and "## A-001" not in stored
    assert stored.startswith(spec.rstrip("\n")) and "`transcript.md` beside this file" in stored
    assert (rdir / "transcript.md").read_text(encoding="utf-8") == appendix
    # A spec with no appendix is stored as written, with no transcript file.
    plain = repo / "trowel-archive" / "r0"
    git(repo, "checkout", "-q", "-")
    write(repo, "spec.md", spec)
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "plain")
    assert j(repo, "init", "--spec", "spec.md", "--run", "r0")["ok"]
    assert (plain / "spec.md").read_text(encoding="utf-8") == spec and not (plain / "transcript.md").exists()


def test_init_stops_on_a_dirty_tree_a_missing_spec_or_no_requirements(repo):
    write(repo, "calc.py", "changed\n")
    assert "uncommitted changes" in j(repo, "init", "--spec", "spec.md", "--run", "a")["stop"]
    git(repo, "checkout", "--", "calc.py")
    assert "no spec at" in j(repo, "init", "--spec", "nope.md", "--run", "b")["stop"]
    write(repo, "empty.md", "# nothing here\n\nJust prose.\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "e")
    assert "no requirements to build" in j(repo, "init", "--spec", "empty.md", "--run", "c")["stop"]


def test_init_stops_on_a_broken_seal(repo, monkeypatch):
    monkeypatch.setenv("TROWEL_DREW_VERIFIER", "none")
    write(repo, "sealed.md", "---\nsealed_by: validate-spec.py sha256:" + "0" * 64 + "\n---\n\n- FR-1: x\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "s")
    assert "seal does not hold" in j(repo, "init", "--spec", "sealed.md", "--run", "d")["stop"]


def _no_docker(repo, monkeypatch):
    """A machine with no Docker daemon, whether or not this one has one: a `docker` that always fails, first on PATH."""
    bin_dir = repo.parent / "no-docker-bin"
    bin_dir.mkdir(exist_ok=True)
    fake = bin_dir / "docker"
    fake.write_text("#!/bin/sh\necho 'Cannot connect to the Docker daemon' >&2\nexit 1\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")


def test_init_blocks_when_the_integration_check_cannot_start(repo, monkeypatch):
    write(repo, "Makefile", "build:\n\ttrue\n\ntest:\n\tpython3 tests/run.py\n\ne2e:\n\tdocker compose up\n")
    write(repo, "spec.md", "- FR-1: x\n- AC-1: the end-to-end check `make e2e` passes.\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "e2e")
    _no_docker(repo, monkeypatch)
    r = j(repo, "init", "--spec", "spec.md", "--run", "e")
    assert r["ok"] and r["integration"]["command"] == "make e2e"
    assert "The build cannot start here." in r["blocked"] and "docker info" in r["blocked"]
    assert "--resume e" in r["blocked"]
    assert "preflight" not in load_state(repo / "trowel-archive" / "e")["steps_done"]


def test_preflight_on_resume_names_the_check_again_from_the_changed_repository(repo, monkeypatch):
    write(repo, "Makefile", "build:\n\ttrue\n\ntest:\n\tpython3 tests/run.py\n\ne2e:\n\tdocker compose up\n")
    write(repo, "spec.md", "- FR-1: x\n- AC-1: the end-to-end check `make e2e` passes.\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "e2e")
    _no_docker(repo, monkeypatch)
    assert "docker info" in j(repo, "init", "--spec", "spec.md", "--run", "g")["blocked"]
    write(repo, "Makefile", "build:\n\ttrue\n\ntest:\n\tpython3 tests/run.py\n\ne2e:\n\tpython3 tests/e2e.py\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "no docker")
    p = j(repo, "preflight", "--run", "g")
    assert not p["blocked"] and not any(n["command"] == "docker info" for n in p["integration"]["needs"])
    assert "preflight" in load_state(repo / "trowel-archive" / "g")["steps_done"]


def test_init_asks_for_the_finder_and_preflight_takes_its_answer(repo):
    write(repo, "spec.md", "- FR-1: x\n- AC-1: an integration test proves it.\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "s")
    r = j(repo, "init", "--spec", "spec.md", "--run", "f")
    assert r["finder"] and "preflight" not in r
    assert j(repo, "resume", "--run", "f")["finder"]
    p = j(repo, "preflight", "--run", "f", "--command", "make test", "--need", "python3 -V")
    assert p["ok"] and not p["blocked"] and p["integration"]["command"] == "make test"
    assert [x["what"] for x in p["ran"]][:2] == ["make on PATH", "named by the finder"]
    assert not j(repo, "resume", "--run", "f")["finder"]
    none = j(repo, "preflight", "--run", "f", "--none")
    assert none["integration"] is None and none["warnings"]


FINDER_CMD = ("(cd plugins/forge && uv run --with pytest pytest -q) && (cd plugins/foundry/mcp-server && "
              "uv run --with pytest pytest -q tests/test_measure_run.py tests/test_agent_frontmatter_parse.py)")


def _finder_run(repo, monkeypatch, name):
    """A run that waits for the finder, on a machine with `uv` and no Docker daemon."""
    write(repo, "spec.md", "- FR-1: x\n- AC-1: an integration test proves it.\n")
    write(repo, "plugins/forge/prompts/spec.md", "e.g. a docker compose stack, or testcontainers\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "s")
    _no_docker(repo, monkeypatch)
    uv = repo.parent / "no-docker-bin" / "uv"
    uv.write_text("#!/bin/sh\nexit 0\n")
    uv.chmod(0o755)
    assert j(repo, "init", "--spec", "spec.md", "--run", name)["finder"]
    return repo / "trowel-archive" / name


def test_a_compound_check_named_by_the_finder_does_not_block(repo, monkeypatch):
    # 0.4.0 checked the first word, `(cd`: `command -v (cd` is a syntax error, so a valid check blocked the build.
    rdir = _finder_run(repo, monkeypatch, "c")
    p = j(repo, "preflight", "--run", "c", "--command", FINDER_CMD)
    assert p["ok"] and not p["blocked"], p["blocked"]
    assert p["integration"]["command"] == FINDER_CMD and p["integration"]["dry_run"] is None
    assert [(x["cmd"], x["exit"]) for x in p["ran"]][:1] == [("command -v uv", 0)]
    assert not any(x["cmd"] == "docker info" for x in p["ran"])
    assert "preflight" in load_state(rdir)["steps_done"]


def test_a_stored_check_has_its_needs_worked_out_again_on_resume(repo, monkeypatch):
    # A run blocked by 0.4.0 holds the bad need in its state; reading it back blocked every resume.
    rdir = _finder_run(repo, monkeypatch, "s")
    st = load_state(rdir)
    st["integration"] = {"command": FINDER_CMD, "cwd": "", "source": "named by the finder agent", "exists": True, "dry_run": None,
                         "needs": [{"what": "(cd on PATH", "command": "command -v (cd"},
                                   {"what": "a running Docker daemon (the check's definition uses containers)", "command": "docker info"}]}
    write_json(rdir / "state.json", st)
    assert not j(repo, "resume", "--run", "s")["finder"]
    p = j(repo, "preflight", "--run", "s")
    assert p["ok"] and not p["blocked"], p["blocked"]
    assert [n["command"] for n in p["integration"]["needs"]] == ["command -v uv"]
    assert p["integration"]["command"] == FINDER_CMD and p["integration"]["source"] == "named by the finder agent"
    assert load_state(rdir)["integration"]["needs"] == p["integration"]["needs"]
    assert "preflight" in load_state(rdir)["steps_done"]


def test_the_finders_prerequisites_are_kept_with_the_check_and_run_again_on_resume(repo, monkeypatch):
    rdir = _finder_run(repo, monkeypatch, "n")
    gate = repo.parent / "gate"
    p = j(repo, "preflight", "--run", "n", "--command", FINDER_CMD, "--need", f"test -f {gate}")
    assert "named by the finder" in p["blocked"] and str(gate) in p["blocked"]
    assert load_state(rdir)["integration"]["finder_needs"] == [f"test -f {gate}"]
    again = j(repo, "preflight", "--run", "n")  # what a resume runs: no --command, no --need
    assert str(gate) in again["blocked"]
    gate.write_text("")
    done = j(repo, "preflight", "--run", "n")
    assert not done["blocked"] and ("named by the finder", f"test -f {gate}", 0) in [(x["what"], x["cmd"], x["exit"]) for x in done["ran"]]
    assert done["integration"]["finder_needs"] == [f"test -f {gate}"]


def test_plan_gate_writes_briefs_or_lists_errors(run):
    root, name, rdir = run
    write_json(rdir / "plan.json", single_plan(slices=[]))
    bad = j(root, "plan", "--run", name)
    assert bad["ok"] and not bad["passed"] and bad["errors"] == ["slices: empty"]
    write_json(rdir / "plan.json", single_plan())
    good = j(root, "plan", "--run", name)
    assert good["passed"] and good["plan"]["mode"] == "single" and good["plan"]["slices"][0]["brief"].endswith("all.md")


def test_resume_reports_rounds_and_bumps_the_epoch(run):
    root, name, rdir = run
    r = j(root, "resume", "--run", name)
    assert r["ok"] and r["epoch"] == 1 and r["rounds"] == {} and r["built"] == [] and r["plan"]["mode"] == "single"
    write(root, "calc.py", "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
    assert j(root, "commit", "--run", name, "--as", "all", "-m", "sub")["ok"]
    j(root, "verify", "--run", name, "--round", "1")
    write_json(rdir / "checks" / "spec-r1.json", {"verdicts": [], "gaps": [{"id": "G-001", "file": "calc.py", "requirement_ids": ["FR-002"]}]})
    r = j(root, "resume", "--run", name)
    assert r["epoch"] == 2 and r["built"] == ["all"]
    assert r["rounds"]["1"] == {"verify": [], "stuck": {}, "spec": [{"id": "G-001", "file": "calc.py", "requirement_ids": ["FR-002"]}], "fixed": False}
    git(root, "checkout", "-q", "main")
    assert "check it out first" in j(root, "resume", "--run", name)["stop"]
    assert "no run" in j(root, "resume", "--run", "ghost")["stop"]


def test_calls_are_recorded_per_epoch(run):
    root, name, rdir = run
    j(root, "--calls", json.dumps({"epoch": 0, "total": 5, "by": {"clerk": 3}, "concerns": ["c"]}), "resume", "--run", name)
    assert load_state(rdir)["agent_calls"]["0"]["total"] == 5


def test_job_runs_detached_and_returns_the_result_when_done(run):
    root, name, rdir = run
    env = {**os.environ, "TROWEL_JOB_WAIT": "60"}
    cmd = [sys.executable, str(PLUGIN / "scripts" / "trowel.py"), "--root", str(root), "--job", "v1", "verify", "--run", name, "--round", "1"]
    out = json.loads(subprocess.run(cmd, capture_output=True, text=True, env=env, check=True).stdout)
    assert out["round"] == 1 and (rdir / "jobs" / "v1.json").is_file()
    again = json.loads(subprocess.run(cmd, capture_output=True, text=True, env=env, check=True).stdout)
    assert again == out


def test_usage_error_exits_2(repo):
    assert subprocess.run([sys.executable, str(PLUGIN / "scripts" / "trowel.py"), "bogus"], capture_output=True).returncode == 2


def test_merge_spec_joins_shares_and_renumbers_gaps(run):
    root, name, rdir = run
    write_json(rdir / "checks" / "spec-r1-1.json", {"verdicts": [{"requirement_id": "FR-001", "verdict": "WRONG"}],
                                                    "gaps": [{"id": "G-001", "file": "calc.py", "requirement_ids": ["FR-001"]}], "patterns": ["p1"]})
    write_json(rdir / "checks" / "spec-r1-2.json", {"verdicts": [{"requirement_id": "FR-002", "verdict": "PARTIAL"}],
                                                    "gaps": [{"id": "G-001", "file": "", "requirement_ids": ["FR-002"]}], "method_note": "n2"})
    r = j(root, "merge-spec", "--run", name, "--parts", "3")
    assert r["ok"] and r["missing"] == [3]
    assert [g["id"] for g in r["open"]] == ["G-001", "G-002"] and r["open"][1]["requirement_ids"] == ["FR-002"]
    merged = json.loads((rdir / "checks" / "spec-r1.json").read_text())
    assert [v["requirement_id"] for v in merged["verdicts"]] == ["FR-001", "FR-002"] and merged["patterns"] == ["p1"]
    assert merged["gaps"][1]["share"] == 2 and merged["gaps"][1]["share_id"] == "G-001" and "share 2: n2" in merged["method_note"]


def test_init_hands_the_workflow_its_spec_check_shares(repo):
    r = j(repo, "init", "--spec", "spec.md", "--run", "sh1")
    assert r["plan"]["shares"] == [load_state(repo / "trowel-archive" / "sh1")["plan"]["slices"]["all"]["requirement_ids"]]


def test_resume_after_a_blocked_preflight_passes_once_the_missing_tool_is_installed(repo, tmp_path):
    tool = tmp_path / "bin" / "buildtool"
    write(repo, "Makefile", MAKEFILE.replace("build:\n", f"build:\n\t{tool}\n"))
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "build needs a tool")
    r = j(repo, "init", "--spec", "spec.md", "--run", "m")
    assert "exited 2" in r["blocked"] and "--resume m" in r["blocked"]  # make turns the shell's 127 into 2, which is cached
    tool.parent.mkdir(); tool.write_text("#!/bin/sh\nexit 0\n"); tool.chmod(0o755)
    p = j(repo, "preflight", "--run", "m")
    assert p["ok"] and "preflight" in load_state(repo / "trowel-archive" / "m")["steps_done"]


def test_preflight_installs_node_dependencies_a_fresh_worktree_lacks(repo, tmp_path, monkeypatch):
    write(repo, "web/package.json", '{"scripts": {"build": "tsc"}}')
    write(repo, "web/package-lock.json", "{}")
    write(repo, ".gitignore", "__pycache__/\nnode_modules/\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "web")
    npm = tmp_path / "bin" / "npm"
    npm.parent.mkdir()
    npm.write_text('#!/bin/sh\nif [ "$1" = ci ]; then mkdir node_modules; exit 0; fi\n[ -d node_modules ] || exit 127\n')
    npm.chmod(0o755)
    monkeypatch.setenv("PATH", f"{npm.parent}:{os.environ['PATH']}")
    r = j(repo, "init", "--spec", "spec.md", "--run", "n")
    assert not r["blocked"], r["blocked"]
    assert [(x["cmd"], x["exit"]) for x in r["preflight"]][:1] == [("npm ci", 0)]
    st = load_state(repo / "trowel-archive" / "n")
    assert "preflight" in st["steps_done"] and any("npm ci" in c for c in st["concerns"])
    assert not git(repo, "status", "--porcelain", "--", "web")


def test_preflight_installs_nothing_without_a_lockfile_or_into_a_tracked_tree(repo):
    import land
    write(repo, "web/package.json", '{"scripts": {"build": "tsc"}}')
    cmds = {"build": [{"cmd": "npm run build", "cwd": "web"}]}
    assert land.missing_installs(repo, cmds) == []                       # no lockfile: an install would write one
    write(repo, "web/package-lock.json", "{}")
    assert land.missing_installs(repo, cmds) == []                       # node_modules not ignored: it would dirty the tree
    write(repo, ".gitignore", "node_modules/\n")
    assert land.missing_installs(repo, cmds) == [("web", "npm ci")]
    (repo / "web" / "package-lock.json").rename(repo / "web" / "yarn.lock")
    assert land.missing_installs(repo, cmds) == [("web", "yarn install --frozen-lockfile")]
    write(repo, "web/.yarnrc.yml", "nodeLinker: node-modules\n")
    assert land.missing_installs(repo, cmds) == [("web", "yarn install --immutable")]
    (repo / "web" / "node_modules").mkdir()
    assert land.missing_installs(repo, cmds) == []


def test_a_missing_build_tool_blocks_with_a_hint_and_is_run_again_on_resume(repo, tmp_path):
    import land
    rdir = repo / "trowel-archive" / "h"
    assert not j(repo, "init", "--spec", "spec.md", "--run", "h")["blocked"]
    tool = tmp_path / "buildtool"
    st = load_state(rdir)
    st["commands"]["build"] = [{"cmd": str(tool), "cwd": ""}]
    write_json(rdir / "state.json", st)
    pf = land.preflight(repo, rdir, None)
    assert not pf["ok"] and "exited 127" in pf["stop"] and "dependencies are probably not installed" in pf["stop"]
    tool.write_text("#!/bin/sh\nexit 0\n"); tool.chmod(0o755)
    assert land.preflight(repo, rdir, None)["ok"]


def test_a_run_after_another_keeps_its_base_commit(run):
    root, name, rdir = run
    first_base = load_state(rdir)["base_commit"]
    write(root, "calc.py", "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
    assert j(root, "commit", "--run", name, "--as", "all", "-m", "sub")["ok"]
    r = j(root, "init", "--spec", "spec.md", "--run", "second", "--after", name)
    assert r["ok"] and not r["stop"]
    st = load_state(root / "trowel-archive" / "second")
    assert st["base_commit"] == first_base and st["start_commit"] == head(root) != first_base and st["after"] == name
    assert "no such run" in j(root, "init", "--spec", "spec.md", "--run", "third", "--after", "ghost")["stop"]
    assert "Give one of them" in j(root, "args", "spec.md", "--after", name, "--resume", name)["stop"]


def test_resume_runs_again_what_a_dead_agent_left(run):
    root, name, rdir = run
    write(root, "calc.py", "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n")
    assert j(root, "commit", "--run", name, "--as", "all", "-m", "half")["ok"]
    j(root, "verify", "--run", name, "--round", "1")
    write_json(rdir / "fixes" / "r1-all.json", {"fixes": []})
    assert j(root, "resume", "--run", name)["built"] == ["all"]
    calls = json.dumps({"epoch": 1, "total": 3, "by": {}, "died": ["build:all", "fix:all:r1"]})
    j(root, "--calls", calls, "verify", "--run", name, "--round", "1")
    r = j(root, "resume", "--run", name)
    assert r["built"] == [] and r["rounds"]["1"]["fixed"] is False
    assert j(root, "resume", "--run", name)["built"] == ["all"]  # only the invocation that just stopped counts


def test_preflight_sees_node_modules_that_is_behind_the_lockfile(repo):
    import land
    lock = {"packages": {"": {"name": "web"}, "node_modules/left-pad": {"version": "1.3.0"},
                         "node_modules/@radix-ui/react-slider": {"version": "1.5.0"},
                         "node_modules/@esbuild/win32-x64": {"version": "0.20.0", "optional": True},
                         "node_modules/@ghost/ui": {"resolved": "packages/ui", "link": True}}}
    write(repo, "web/package.json", '{"scripts": {"build": "tsc"}}')
    write(repo, "web/package-lock.json", json.dumps(lock))
    write(repo, ".gitignore", "node_modules/\n")
    cmds = {"build": [{"cmd": "npm run build", "cwd": "web"}]}
    (repo / "web" / "node_modules").mkdir()
    assert land.stale_installs(repo, cmds) == []  # no record of what was installed: nothing to compare
    write(repo, "web/node_modules/.package-lock.json", json.dumps({"packages": {"node_modules/left-pad": {"version": "1.3.0"}}}))
    assert land.stale_installs(repo, cmds) == [("web", "npm ci", ["@radix-ui/react-slider"])]
    write(repo, "web/node_modules/.package-lock.json", json.dumps({"packages": {
        "node_modules/left-pad": {"version": "1.3.0"}, "node_modules/@radix-ui/react-slider": {"version": "1.5.0"}}}))
    assert land.stale_installs(repo, cmds) == []


def test_model_flags_are_checked_and_handed_to_the_workflow(repo):
    assert "models" not in j(repo, "args", "spec.md")["args"]  # nothing asked: the run keeps its defaults
    r = j(repo, "args", "spec.md", "--model", "sonnet", "--builder-model", "opus")
    assert r["args"]["models"] == {"builder": "opus", "fixer": "sonnet", "checker": "sonnet", "planner": "sonnet"}
    assert j(repo, "args", "spec.md", "--fixer-model", "haiku")["args"]["models"] == {"fixer": "haiku"}
    assert j(repo, "args", "--resume", "r9", "--model", "fable")["args"]["models"]["checker"] == "fable"
    bad = j(repo, "args", "spec.md", "--model", "gpt")
    assert not bad["ok"] and "no model named gpt" in bad["stop"] and "opus, sonnet, haiku, fable, inherit" in bad["stop"]
    assert "no model named gpt" in j(repo, "init", "--spec", "spec.md", "--run", "bad", "--checker-model", "gpt")["stop"]
    assert not (repo / "trowel-archive" / "bad").exists()


def test_a_run_starts_on_the_default_models_or_the_ones_asked_for(repo):
    r = j(repo, "init", "--spec", "spec.md", "--run", "m1", "--no-branch")
    assert r["models"] == {"builder": "opus", "fixer": "opus", "checker": "inherit", "planner": "inherit"}
    r = j(repo, "init", "--spec", "spec.md", "--run", "m2", "--no-branch", "--builder-model", "sonnet", "--checker-model", "opus")
    assert r["models"] == {"builder": "sonnet", "fixer": "opus", "checker": "opus", "planner": "inherit"}
    st = load_state(repo / "trowel-archive" / "m2")
    assert st["models"]["builder"] == "sonnet"
    assert [e["by"] for e in st["events"] if e["step"] == "models"] == ["init"]


def test_model_prints_a_runs_models_and_changes_them(run):
    root, name, rdir = run
    shown = j(root, "model", "--run", name)
    assert shown["ok"] and shown["changed"] == {} and "applies" not in shown
    assert shown["models"] == {"builder": "opus", "fixer": "opus", "checker": "inherit", "planner": "inherit"}
    r = j(root, "model", "--run", name, "--builder-model", "sonnet", "--fixer-model", "opus")
    assert r["changed"] == {"builder": ["opus", "sonnet"]}  # the fixer was on opus already
    assert r["models"]["builder"] == "sonnet" and "from now on" in r["applies"]
    assert load_state(rdir)["models"]["builder"] == "sonnet"
    again = j(root, "model", "--run", name, "--builder-model", "sonnet")
    assert again["changed"] == {} and "applies" not in again
    everything = j(root, "model", "--run", name, "--model", "inherit")
    assert set(everything["models"].values()) == {"inherit"} and set(everything["changed"]) == {"builder", "fixer"}
    assert "no model named o4" in j(root, "model", "--run", name, "--model", "o4")["stop"]
    assert "no run nope" in j(root, "model", "--run", "nope")["stop"]


def test_model_without_a_run_takes_the_one_that_changed_last(repo):
    assert "no run under" in j(repo, "model")["stop"]
    j(repo, "init", "--spec", "spec.md", "--run", "older", "--no-branch")
    j(repo, "init", "--spec", "spec.md", "--run", "newer", "--no-branch")
    assert j(repo, "model", "--checker-model", "haiku")["run"] == "newer"
    os.utime(repo / "trowel-archive" / "older" / "state.json")
    r = j(repo, "model")
    assert r["run"] == "older" and r["models"]["checker"] == "inherit"


def test_every_command_of_a_run_answers_with_its_models_as_they_are_now(run):
    root, name, _rdir = run
    assert j(root, "plan", "--run", name)["models"]["builder"] == "opus"
    j(root, "model", "--run", name, "--builder-model", "haiku")
    # the workflow reads the change from whichever command it runs next
    assert j(root, "plan", "--run", name)["models"]["builder"] == "haiku"
    assert j(root, "report", "--run", name)["models"]["builder"] == "haiku"
    assert "models" not in j(root, "args", "spec.md")


def test_resume_takes_new_models_and_the_report_says_what_changed(run):
    root, name, rdir = run
    r = j(root, "resume", "--run", name, "--model", "sonnet")
    assert r["ok"] and set(r["models"].values()) == {"sonnet"}
    assert "no model named x" in j(root, "resume", "--run", name, "--model", "x")["stop"]
    j(root, "model", "--run", name, "--checker-model", "inherit")
    j(root, "report", "--run", name)
    text = (rdir / "report.md").read_text(encoding="utf-8")
    assert "- Models: builder sonnet, fixer sonnet, checker inherit, planner sonnet; changed 2 times during the run." in text
    plain = j(root, "init", "--spec", "spec.md", "--run", "plain", "--no-branch", "--builder-model", "sonnet")
    assert plain["ok"]
    j(root, "report", "--run", "plain")
    assert "- Models: builder sonnet, fixer opus, checker inherit, planner inherit." in (root / "trowel-archive" / "plain" / "report.md").read_text()


def test_the_build_command_tells_the_session_how_to_change_models_mid_run():
    """The session that launched a run is the one a person asks; its instructions must name the command and its limits."""
    text = (PLUGIN / "commands" / "build.md").read_text(encoding="utf-8")
    assert "model --run '<args.run>'" in text and "It is the only trowel command you run yourself" in text
    for flag in ("--model M", "--builder-model M", "--fixer-model M", "--checker-model M", "--planner-model M"):
        assert flag in text, flag
    for name in ("opus", "sonnet", "haiku", "fable", "inherit"):
        assert f"`{name}`" in text, name
    assert "--resume <run> --model <M>" in text  # a paused run cannot switch models in place
    model = (PLUGIN / "commands" / "model.md").read_text(encoding="utf-8")
    assert 'scripts/trowel" --root "${CLAUDE_PROJECT_DIR:-$PWD}" model $ARGUMENTS' in model
