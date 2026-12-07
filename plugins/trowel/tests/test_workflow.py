"""The build workflow parses, keeps its declared shape, and routes in code.

workflow_harness.mjs wraps workflows/build.js the way the Workflow runtime
does, checks the wrapped file with ``node --check``, and drives it with
scripted agents and scripted ``trowel`` command results. This covers every
branch of the script: one builder or a planned split, a plan refused then
revised or never fixed, a preflight stop, the finder, verify -> fix ->
re-verify, the round cap, the agent cap, and resuming at each stage. The
trowel commands themselves are covered by the other test files.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPT = PLUGIN / "workflows" / "build.js"
HARNESS = Path(__file__).resolve().parent / "workflow_harness.mjs"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def _run(scenario: str) -> dict:
    out = subprocess.run([NODE, str(HARNESS), str(SCRIPT), scenario], capture_output=True, text=True, timeout=60, check=True)
    d = json.loads(out.stdout)
    assert d["schemaProblems"] == []
    return d


@pytest.fixture(scope="module")
def single() -> dict:
    return _run("single")


@pytest.fixture(scope="module")
def split() -> dict:
    return _run("split")


def _cmds(d: dict) -> list[str]:
    return [c["cmd"] for c in d["commands"]]


def test_wrapped_script_passes_node_check(single):
    subprocess.run([NODE, "--check", single["syntaxFile"]], check=True, capture_output=True, text=True)


def test_meta_phases_match_every_phase_call():
    source = SCRIPT.read_text(encoding="utf-8")
    meta_block, body = source.split("\n}\n", 1)
    declared = re.findall(r"\{ title: '([^']+)'", meta_block)
    called = set(re.findall(r"\bphase\('([^']+)'\)", body))
    opts = set(re.findall(r"phase: '([^']+)'", body)) | set(re.findall(r"clerk\(`?[^,]+`?, '([^']+)'", body))
    assert len(declared) == len(set(declared))
    assert called == set(declared)
    assert opts <= set(declared), opts - set(declared)


def test_the_script_stays_small():
    assert len(SCRIPT.read_text(encoding="utf-8").splitlines()) <= 240


def test_single_builder_run_makes_six_agent_calls(single):
    assert single["result"]["status"] == "done"
    # clerk:models asks code for the models again once the builder has run, before the spec check is handed over
    assert single["labels"] == ["clerk:init", "build:all", "clerk:models", "clerk:verify:r1", "spec:r1", "clerk:report"]
    assert single["phases"] == ["Preflight", "Build", "Verify", "Report"]
    assert single["result"]["agent_calls"] == {"total": 6, "by": {"clerk": 4, "builder": 1, "spec-checker": 1}}
    assert _cmds(single)[0] == "[init-e0] init --spec 'docs/spec.md' --run 'r' --max-rounds 2 --max-agents 60"
    assert _cmds(single)[1] == "model --run 'r'"
    assert _cmds(single)[2] == "[verify-r1-e0] verify --run 'r' --round 1"


def test_code_is_told_the_running_agent_count(single):
    calls = [c["calls"] for c in single["commands"]]
    assert calls[0] is None  # no run state before init
    assert calls[1] == {"epoch": 0, "total": 3, "by": {"clerk": 2, "builder": 1}, "died": []}
    assert calls[3]["total"] == 6 and "concerns" in calls[3]


def test_agents_get_the_right_type_model_and_effort(single, split):
    o = {**single["options"], **split["options"]}
    assert o["build:all"]["agentType"] == "trowel:builder" and o["build:all"]["model"] == "opus"
    assert o["spec:r1"]["agentType"] == "trowel:spec-checker" and o["spec:r1"]["effort"] == "max"
    assert o["plan"]["agentType"] == ""  # a general-purpose agent reading prompts/planner.md
    assert o["spec:r1"]["model"] == "" and o["plan"]["model"] == ""  # "inherit": the session's model, so none is named
    assert all(v["model"] == "" for k, v in o.items() if k.startswith("clerk:"))
    assert all(v["effort"] == "low" and v["agentType"] == "" for k, v in o.items() if k.startswith("clerk:"))


def test_single_builder_gets_the_whole_spec_and_the_integration_rule(single):
    p = single["prompts"]["build:all"]
    assert "Build the whole spec: /p/trowel-archive/r/spec.md is your brief, verbatim." in p
    assert "commit --run 'r' --as all -m" in p and "you own only" not in p
    assert "The spec names no integration check." in p
    d = _run("find-fix")
    assert "--job integ-all-e0 integration --run 'r'" in d["prompts"]["build:all"]


def test_split_plans_then_builds_waves_in_order(split):
    labels = split["labels"]
    assert labels[:2] == ["clerk:init", "plan"]
    assert labels.index("build:core") < labels.index("build:api") and "build:cli" in labels
    p = split["prompts"]["build:api"]
    assert "Your brief: /b/api.md" in p and "you own only: api/" in p and "--as api -m" in p
    assert "prompts/planner.md" in split["prompts"]["plan"] and "'/plugin/scripts/trowel' --root '/p' plan --run 'r'" in split["prompts"]["plan"]
    assert split["result"]["agent_calls"]["by"] == {"clerk": 6, "planner": 1, "builder": 3, "spec-checker": 3}


def test_a_slice_starts_when_its_own_dependencies_finish_not_its_wave():
    d = _run("chains")
    ev = d["events"]
    assert ev.index("end:build:core") < ev.index("start:build:api") < ev.index("end:build:slow")
    assert ev.index("end:build:slow") < ev.index("start:build:late")
    assert d["result"]["agent_calls"]["by"]["builder"] == 4


def test_plan_refused_then_revised_gets_its_errors():
    d = _run("plan-revised")
    assert d["labels"][:3] == ["clerk:init", "plan", "plan:rev1"]
    assert "- core: writes behaviour but owns no requirement (S2)" in d["prompts"]["plan:rev1"]
    assert d["result"]["status"] == "done"


def test_plan_that_never_passes_blocks_before_any_builder():
    d = _run("plan-stuck")
    assert d["result"]["status"] == "blocked" and "s1 and s2 both own api/" in d["result"]["message"]
    assert not any(x.startswith("build:") for x in d["labels"])


def test_preflight_stop_blocks_before_building():
    d = _run("preflight-stop")
    assert d["result"]["status"] == "blocked" and "Cannot connect to the Docker daemon" in d["result"]["message"]
    assert d["labels"] == ["clerk:init"]


def test_finder_names_the_check_when_detection_fails():
    d = _run("finder")
    assert d["labels"][:3] == ["clerk:init", "finder", "build:all"]
    assert d["options"]["finder"]["effort"] == "low"
    assert "--job preflight-e0 preflight --run 'r' --command" in d["prompts"]["finder"] and "--none" in d["prompts"]["finder"]
    assert "Integration check: `mage metrics`" in d["prompts"]["build:all"]
    blocked = _run("finder-blocked")
    assert blocked["result"]["status"] == "blocked" and "command -v mage" in blocked["result"]["message"]


def test_init_stop():
    d = _run("init-stop")
    assert d["result"]["status"] == "stopped" and d["labels"] == ["clerk:init"]


def test_verify_fix_reverify_batches_everything_into_one_fixer():
    d = _run("find-fix")
    labels = d["labels"]
    assert labels[2:] == ["clerk:models", "clerk:verify:r1", "spec:r1", "fix:all:r1", "clerk:models", "clerk:verify:r2", "spec:r2",
                          "clerk:report"]
    fix = d["prompts"]["fix:all:r1"]
    assert "Fix every one of these: V1-1, G-001." in fix and "checks/verify-r1.json" in fix and "checks/spec-r1.json" in fix
    assert "--as fix:all" in fix and "fixes/r1-all.json" in fix and "--job integ-fix-all-r1-e0 integration" in fix
    assert d["options"]["fix:all:r1"]["agentType"] == "trowel:fixer" and d["options"]["fix:all:r1"]["model"] == "opus"
    assert "Re-check only these gaps after fix round 1: G-001." in d["prompts"]["spec:r2"]
    assert "Check every requirement" in d["prompts"]["spec:r1"]
    assert d["phases"] == ["Preflight", "Build", "Verify", "Fix", "Verify", "Report"]


def test_no_open_gaps_means_no_recheck():
    d = _run("failures-only")
    assert "spec:r2" not in d["labels"] and "clerk:verify:r2" in d["labels"]


def test_round_cap_stops_fixing_and_reports_what_remains():
    d = _run("round-cap")
    assert [x for x in d["labels"] if x.startswith("fix:")] == ["fix:all:r1", "fix:all:r2"]
    assert d["labels"][-3:] == ["clerk:verify:r3", "spec:r3", "clerk:report"]
    assert any("after 2 fix rounds these remain: V3-1, G-001" in c for c in d["result"]["concerns"])
    assert d["result"]["agent_calls"]["total"] == 14


def test_what_a_fixer_could_not_fix_is_parked_after_one_more_look():
    d = _run("parked")
    fixers = [x for x in d["labels"] if x.startswith("fix:")]
    assert fixers == ["fix:all:r1", "fix:all:r2"]  # five rounds allowed; the parked items earn no third
    r1, r2 = d["prompts"]["fix:all:r1"], d["prompts"]["fix:all:r2"]
    assert "V1-1, G-001, G-002" in r1
    assert "G-002" in r2 and "G-001" not in r2.split("\n")[0] and "V2-1" not in r2.split("\n")[0]
    assert "Re-check only these gaps after fix round 1: G-001, G-002." in d["prompts"]["spec:r2"]  # the one more look
    assert "fixes/r1-*.json" in d["prompts"]["spec:r2"]
    assert "Re-check only these gaps after fix round 2: G-002." in d["prompts"]["spec:r3"]
    assert any("parked" in c and "V3-1, G-001" in c for c in d["result"].get("concerns", [])) or "parked" in json.dumps(d["result"])


def test_an_agent_that_gives_nothing_is_tried_again_in_place():
    d = _run("retry")
    assert d["labels"].count("build:all") == 2 and d["result"]["status"] == "done"
    assert d["result"]["agent_calls"]["by"]["builder"] == 1  # a retry is the same call, not another against the cap


def test_when_no_agent_can_run_the_run_pauses_and_says_how_to_continue():
    d = _run("outage")
    r = d["result"]
    assert r["status"] == "paused" and "paused, not failed" in r["message"] and "usage limit" in r["message"]
    assert "To continue on another model instead: /trowel:build --resume r --model" in r["message"]
    assert r["died"][0] == "build:all" and "clerk:verify:r1" in r["died"]
    assert d["labels"].count("build:all") == 3 and "clerk:report" not in d["labels"]


def test_zero_rounds_reports_without_fixing():
    d = _run("no-rounds")
    assert not any(x.startswith("fix:") for x in d["labels"])
    assert any("after 0 fix rounds these remain: G-001" in c for c in d["result"]["concerns"])


def test_split_failures_and_gaps_go_to_the_owning_slice():
    d = _run("split-fix")
    p = d["prompts"]
    assert "against slice cli: V1-1, V1-3, G-002." in p["fix:cli:r1"]  # by file; unowned to the last slice; by requirement
    assert "against slice core: V1-2." in p["fix:core:r1"]  # by test name
    assert "against slice api: G-001." in p["fix:api:r1"]  # by file
    assert "Your slice's brief: /b/cli.md" in p["fix:cli:r1"]
    assert "--as fix:cli -m" in p["fix:cli:r1"] and "--also" not in p["fix:cli:r1"]  # every slice has a fixer this round


def test_round_two_routes_a_gap_by_its_round_one_file_and_frees_idle_slices():
    d = _run("split-recheck")
    p = d["prompts"]
    assert "against slice api: G-001." in p["fix:api:r2"]  # the re-check's reply left the file out
    assert "--as fix:api --also core,cli -m" in p["fix:api:r2"] and "may also commit their files" in p["fix:api:r2"]
    assert "against slice core: G-002." in p["fix:core:r1"]  # a test file beside core's listed file


def test_agent_cap_stops_before_the_next_agent_and_still_reports():
    d = _run("capped")
    assert d["result"]["status"] == "capped" and not any(x.startswith("fix:") for x in d["labels"])
    assert d["labels"][-1] == "clerk:report" and d["result"]["agent_calls"]["total"] == 6
    assert {"clerk:verify:r1", "spec:r1"} <= set(d["labels"])  # round 1 was checked; the cap fell on the fixer
    assert any("cap of 6 agent calls" in c for c in d["result"]["concerns"])


def test_resume_after_a_checked_round_goes_straight_to_the_fixer():
    d = _run("resume-fix")
    assert d["labels"] == ["clerk:resume", "fix:all:r1", "clerk:models", "clerk:verify:r2", "spec:r2", "clerk:report"]
    assert "Fix every one of these: V1-1, G-001." in d["prompts"]["fix:all:r1"]
    assert d["commands"][0]["calls"] is None  # the epoch is unknown until resume answers
    assert d["commands"][1]["calls"]["epoch"] == 1


def test_resume_mid_build_builds_only_unbuilt_slices():
    d = _run("resume-build")
    assert [x for x in d["labels"] if x.startswith("build:")] == ["build:api", "build:cli"]
    assert "plan" not in d["labels"]


def test_resume_after_a_preflight_stop_reruns_preflight():
    d = _run("resume-preflight")
    assert d["labels"][:3] == ["clerk:resume", "clerk:preflight", "build:all"]
    assert _cmds(d)[1] == "[preflight-e1] preflight --run 'r'"


def test_large_spec_is_checked_in_shares_side_by_side_then_joined():
    d = _run("shares")
    assert d["labels"][2:7] == ["clerk:models", "clerk:verify:r1", "spec:r1:1", "spec:r1:2", "clerk:merge-spec"]
    p1, p2 = d["prompts"]["spec:r1:1"], d["prompts"]["spec:r1:2"]
    assert "Judge only these requirements, share 1 of 2" in p1 and ": FR-1." in p1 and "You also own the displacement audit." in p1
    assert ": FR-2." in p2 and "Skip the displacement audit" in p2 and "checks/spec-r1-2.json" in p2
    assert "[merge-spec" not in _cmds(d)[3] and "merge-spec --run 'r' --parts 2" in _cmds(d)[3]
    assert "Fix every one of these: G-001." in d["prompts"]["fix:all:r1"]
    assert "Re-check only these gaps after fix round 1: G-001." in d["prompts"]["spec:r2"]
    assert d["result"]["agent_calls"]["by"]["spec-checker"] == 3


def test_a_share_that_produces_nothing_is_a_concern():
    d = _run("shares-missing")
    assert any("spec check shares 2 produced nothing" in c for c in d["result"]["concerns"])


def test_each_slice_is_spec_checked_as_soon_as_it_lands(split):
    labels = split["labels"]
    # core's check starts right after core is built, before the code check that waits for every slice
    assert labels.index("build:core") < labels.index("spec:r1:core") < labels.index("clerk:verify:r1")
    assert {"spec:r1:api", "spec:r1:cli"} <= set(labels)
    p = split["prompts"]["spec:r1:api"]
    assert "Judge only the requirements slice api owns" in p and ": FR-2." in p
    assert "displacement audit for this slice's files: api/" in p and "checks/spec-r1-2.json" in p
    assert "merge-spec --run 'r' --parts 3" in " ".join(_cmds(split))


def test_resume_skips_slices_already_checked():
    d = _run("resume-checked")
    assert "spec:r1:core" not in d["labels"] and {"spec:r1:api", "spec:r1:cli"} <= set(d["labels"])


def _models(d: dict) -> dict:
    """label -> the model each agent was handed over with ('' when none was named), last hand-over winning."""
    return {x["label"]: x["model"] for x in d["ran"]}


def test_model_flags_reach_init_and_each_role_runs_on_its_model():
    d = _run("models-flags")
    assert _cmds(d)[0].endswith("--max-agents 60 --builder-model 'haiku' --fixer-model 'sonnet' --checker-model 'sonnet' --planner-model 'sonnet'")
    m = _models(d)
    assert m["plan"] == "sonnet" and {m["build:core"], m["build:api"], m["build:cli"]} == {"haiku"}
    assert m["spec:r1:core"] == "sonnet" and m["fix:cli:r1"] == "sonnet"
    assert all(v == "" for k, v in m.items() if k.startswith("clerk:"))  # clerks only copy a command's output


def test_a_model_changed_during_the_run_reaches_every_agent_not_yet_started():
    d = _run("models-changed")
    m, labels = _models(d), d["labels"]
    assert m["build:core"] == "opus"  # started before anybody changed anything
    # core has run, so code is asked again before api and cli start, once for both
    assert labels.index("build:core") < labels.index("clerk:models") < min(labels.index("build:api"), labels.index("build:cli"))
    assert labels[:labels.index("build:api")].count("clerk:models") == 1
    assert m["build:api"] == "sonnet" and m["build:cli"] == "sonnet"
    assert m["spec:r1:core"] == "" and m["spec:r1:api"] == ""  # checked as they landed, before the second change
    fixer = next(k for k in m if k.startswith("fix:"))
    assert m[fixer] == "fable"  # the second change, asked for at the start of the round
    assert m["spec:r2"] == "haiku"
    assert d["result"]["status"] == "done"


def test_a_first_wave_slice_starts_without_asking_again():
    d = _run("chains")
    first = min(d["labels"].index("build:core"), d["labels"].index("build:slow"))
    assert "clerk:models" not in d["labels"][:first + 2]


def test_when_code_cannot_be_asked_the_agents_run_on_the_models_known():
    d = _run("models-unasked")
    assert d["result"]["status"] == "done" and d["labels"].count("clerk:models") == 3  # tried three times, then on
    assert _models(d)["spec:r1"] == "" and "clerk:verify:r1" in d["labels"]


def test_resume_takes_new_models():
    d = _run("resume-models")
    assert _cmds(d)[0] == "resume --run 'r' --fixer-model 'sonnet'"
    assert _models(d)["fix:all:r1"] == "sonnet"


def test_a_spec_check_that_answered_is_not_reported_as_producing_nothing(single, split):
    for d in (single, split, _run("find-fix"), _run("parked")):
        assert not any("produced nothing" in c for c in d["result"]["concerns"]), d["result"]["concerns"]


def test_a_spec_check_that_gave_nothing_is_a_concern_and_the_run_still_reports():
    d = _run("spec-died")
    assert d["result"]["status"] == "done" and d["labels"][-1] == "clerk:report"
    assert any("the spec check of round 1 produced nothing; requirements are reported unchecked" in c for c in d["result"]["concerns"])
