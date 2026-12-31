"""The forge command line: one JSON line per command, and the transcript and ledger written in code."""

import json
import re
import subprocess
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent
FORGE = PLUGIN / "scripts" / "forge"

OPTS = [{"label": "Shared only", "description": "Every pool node is created on the shared tier."},
        {"label": "Spot opt-in", "description": "The tier is a pool option defaulting to shared."}]
BLOCK = ("Defaults, block 1. Accept all, or name the numbers to change.\n"
         "1. A pool node is created from the snapshot the pool's image names.\n"
         "2. An image builder is created on the shared tier.")
ACCEPT = [{"label": "Accept all", "description": "Both defaults become requirements."},
          {"label": "Change some", "description": "I name the numbers."}]


def forge(root, *args):
    p = subprocess.run([str(FORGE), "--root", str(root), *args], capture_output=True, text=True, timeout=60)
    lines = p.stdout.strip().splitlines()
    assert len(lines) == 1, f"expected one JSON line, got: {p.stdout!r} {p.stderr!r}"
    return json.loads(lines[0])


@pytest.fixture
def session(tmp_path):
    out = forge(tmp_path, "init", "demo thing", "--no-survey")
    assert out["ok"], out
    return tmp_path, out["dir"]


def answer(session, **d):
    root, sdir = session
    (root / sdir / "answer.json").write_text(json.dumps(d))
    return forge(root, "answer", "--dir", sdir)


def test_init_names_the_prompt_to_read_and_refuses_bad_arguments(tmp_path):
    out = forge(tmp_path, "init", "demo thing", "--no-survey", "--cosmetic")
    assert out["ok"] and out["dir"] == "forge-specs/demo-thing"
    prompt = (tmp_path / out["read"]).read_text()
    assert "SESSION INFORMATION" in prompt and f"{FORGE} --dir forge-specs/demo-thing" in prompt
    assert forge(tmp_path, "init", "--bogus")["stop"].startswith("Error: Unknown option")
    assert "Feature name is required" in forge(tmp_path, "init")["stop"]


def test_answer_numbers_the_exchange_and_writes_the_ledger(session):
    root, sdir = session
    out = answer(session, question="Which tier may a pool use?", options=OPTS, answer="Shared only",
                 settles=[{"thing": "pool node", "aspect": "tier", "holds": "created on the shared tier"}])
    assert out == {"ok": True, "a": "A-001", "q": "Q-001", "ledger_added": 1, "ledger_removed": 0}
    t = (root / sdir / "transcript.md").read_text()
    assert "## Q-001\n**Question:** Which tier may a pool use?\n**Options presented:**\n- Shared only — Every pool node" in t
    assert "## A-001\nShared only\n" in t
    assert "- pool node: tier — created on the shared tier — A-001.1" in (root / sdir / "decisions.md").read_text()


def test_answer_refuses_what_would_leave_the_ledger_behind(session):
    root, sdir = session
    before = (root / sdir / "transcript.md").read_text()
    assert "settles" in answer(session, question="Q?", options=OPTS, answer="Shared only")["error"]
    assert "default 2" in answer(session, question=BLOCK, options=ACCEPT, answer="Accept all",
                                 settles=[{"n": 1, "thing": "pool node", "aspect": "created from", "holds": "the snapshot"}])["error"]
    assert "description" in answer(session, question="Q?", options=[{"label": "Yes"}], answer="Yes", nothing_settled="x")["error"]
    assert (root / sdir / "transcript.md").read_text() == before
    assert answer(session, question="Q?", options=OPTS, answer="what is a tier?", nothing_settled="the user asked a question back")["ok"]


def test_a_block_gets_one_line_per_default_and_reports_lines_about_the_same_thing(session):
    answer(session, question="Which tier?", options=OPTS, answer="Shared only",
           settles=[{"thing": "pool node", "aspect": "tier", "holds": "the shared tier"}])
    out = answer(session, question=BLOCK, options=ACCEPT, answer="Accept all",
                 settles=[{"n": 1, "thing": "pool node", "aspect": "created from", "holds": "the snapshot the pool's image names"},
                          {"n": 2, "thing": "image builder", "aspect": "tier", "holds": "always shared"}])
    assert out["ledger_added"] == 2
    assert out["same_thing"] == ["- pool node: tier — the shared tier — A-001.1"]
    root, sdir = session
    assert forge(root, "ledger", "--dir", sdir, "--thing", "the image builder")["lines"] == ["- image builder: tier — always shared — A-002.2"]


def test_a_replacement_must_quote_the_earlier_answer_and_retires_its_ledger_line(session):
    root, sdir = session
    answer(session, question="Which tier?", options=OPTS, answer="Shared only",
           settles=[{"thing": "pool node", "aspect": "tier", "holds": "the shared tier"}])
    new = dict(question="Spot after all?", options=[{"label": "Yes", "description": "A pool node may run on spot."},
                                                     {"label": "No", "description": "Stay shared."}],
               answer="Yes", settles=[{"thing": "pool node", "aspect": "tier", "holds": "spot when the pool says so"}])
    assert "does not contain" in answer(session, **new, replaces=[{"id": "A-001", "words": "every machine runs on shared always"}])["error"]
    assert "is not an answer" in answer(session, **new, replaces=[{"id": "A-099", "words": "Every pool node is created"}])["error"]
    words = "Every pool node is created on the shared tier"
    assert "which ledger line" in answer(session, **new, replaces=[{"id": "A-001", "words": words}])["error"]
    out = answer(session, **new, replaces=[{"id": "A-001", "words": words, "line": "A-001.1"}])
    assert out["ok"] and out["ledger_removed"] == 1
    assert f'## A-002\nYes\n**Replaces:** A-001 — "{words}"' in (root / sdir / "transcript.md").read_text()
    ledger = (root / sdir / "decisions.md").read_text()
    assert "A-001.1" not in ledger and "spot when the pool says so — A-002.1" in ledger


def test_auto_facts_and_the_bootstrap_entry_get_their_own_ids(session):
    root, sdir = session
    assert answer(session, auto=True, tags=["IMPLICIT_FACT:RUNTIME"], label="language", answer="Owned code is Go. [from survey/infra.md]",
                  settles=[{"thing": "owned code", "aspect": "language", "holds": "Go"}])["a"] == "A-AUTO-001"
    assert answer(session, bootstrap=True, question="(Bootstrap, not asked.) The context file states scope.", answer="Add an adapter.",
                  settles=[{"thing": "adapter", "aspect": "scope", "holds": "added"}])["q"] == "Q-000"
    assert answer(session, question="Q?", options=OPTS, answer="Shared only", nothing_settled="test")["q"] == "Q-001"
    t = (root / sdir / "transcript.md").read_text()
    assert "## A-AUTO-001 [IMPLICIT_FACT:RUNTIME] (language)\nOwned code is Go." in t


def _review(root, sdir, flags):
    (root / sdir / "spec-review.json").write_text(json.dumps(
        {"review_version": "v1.0", "verdict": "block" if flags else "pass", "flag_count": len(flags), "flags": flags, "reviewer_order_violation": False}))
    return forge(root, "review", "--dir", sdir)


def test_review_numbers_rounds_and_the_next_one_is_a_recheck(session):
    root, sdir = session
    answer(session, question="Which tier?", options=OPTS, answer="Shared only",
           settles=[{"thing": "pool node", "aspect": "tier", "holds": "the shared tier"}])
    (root / sdir / "spec.md").write_text("# Spec\n\n- FR-001: \"the shared tier\" [from A-001]\n")
    assert forge(root, "review-brief", "--dir", sdir) == {"ok": True, "mode": "full", "round": 1}
    flags = [{"id": f"FLAG-{i:03d}", "citation": "A-001", "typed_row": None, "ambiguity": "x"} for i in range(1, 8)]
    out = _review(root, sdir, flags)
    assert out["ok"] and out["round"] == 1 and out["verdict"] == "block" and len(out["flags"]) == 7
    assert "not in transcript" in _review(root, sdir, [{"id": "FLAG-001", "citation": "A-777", "typed_row": None, "ambiguity": "x"}])["failures"][0]

    answer(session, question="Nodes only?", options=OPTS, answer="Spot opt-in", nothing_settled="test")
    (root / sdir / "spec.md").write_text("# Spec\n\n- FR-001: \"defaulting to shared\" [from A-002]\n")
    brief = forge(root, "review-brief", "--dir", sdir)
    assert brief["mode"] == "recheck" and brief["round"] == 2 and brief["new_answers"] == ["A-002"] and brief["previous_flags"] == 7
    b = json.loads(Path(brief["brief"]).read_text())
    assert "+- FR-001: \"defaulting to shared\"" in Path(b["diff"]).read_text()
    clean = _review(root, sdir, [])
    assert clean["round"] == 2 and clean["mode"] == "recheck" and clean["verdict"] == "pass" and clean["passed"] is False
    assert "not sealed" in forge(root, "validate", "--dir", sdir, "--seal")["stop"]
    final = forge(root, "review-brief", "--dir", sdir)
    assert final["mode"] == "full" and final["round"] == 3 and "full pass" in final["why"]
    done = _review(root, sdir, [])
    assert done["mode"] == "full" and done["passed"] is True
    assert "stop" not in forge(root, "validate", "--dir", sdir, "--seal")
    assert sorted(f.name for f in (root / sdir).glob("spec-review-*.json")) == [f"spec-review-{i}.json" for i in (1, 2, 3)]


def test_validate_and_report_print_one_line(session):
    root, sdir = session
    answer(session, question="Which tier?", options=OPTS, answer="Shared only",
           settles=[{"thing": "pool node", "aspect": "tier", "holds": "the shared tier"}])
    answer(session, question=BLOCK, options=ACCEPT, answer="Accept all",
           settles=[{"n": 1, "thing": "pool node", "aspect": "created from", "holds": "the snapshot"},
                    {"n": 2, "thing": "image builder", "aspect": "tier", "holds": "always shared"}])
    answer(session, question="Builders from the snapshot too?", options=OPTS, answer="Spot opt-in",
           replaces=[{"id": "A-002", "words": "An image builder is created on the shared tier", "line": "A-002.2"}],
           settles=[{"thing": "image builder", "aspect": "tier", "holds": "the pool's tier"}])
    (root / sdir / "spec.md").write_text("# Spec\n")
    out = forge(root, "validate", "--dir", sdir)
    assert out["ok"] is False and out["failures"]
    _review(root, sdir, [{"id": "FLAG-001", "citation": "A-001", "typed_row": None, "ambiguity": "x"}])
    rep = forge(root, "report", "--dir", sdir)
    assert rep["ok"] and "3 questions (1 blocks of defaults" in rep["summary"] and "1 answers replaced, 1 of them defaults" in rep["summary"]
    text = Path(rep["report"]).read_text()
    assert "- Round 1 (full pass): block, 1 flags (A-001)" in text and "| Interview |" in text


def test_a_session_with_no_directory_is_an_error_line(tmp_path):
    assert "no session directory" in forge(tmp_path, "ledger", "--dir", "forge-specs/none")["error"]


def test_help_names_every_command_and_every_flag():
    """The help is short, so it is checked against what it describes instead of being trusted to keep up."""
    text = (PLUGIN / "commands" / "help.md").read_text()
    for cmd in sorted(f.stem for f in (PLUGIN / "commands").glob("*.md")):
        if cmd != "help":
            assert f"/forge:{cmd}" in text, f"help does not mention /forge:{cmd}"
    hint = re.search(r'^argument-hint: "(.*)"$', (PLUGIN / "commands" / "plan.md").read_text(), re.MULTILINE).group(1)
    setup = (PLUGIN / "scripts" / "session.py").read_text()
    flags = set(re.findall(r"--[a-z-]+", hint)) | {"--prompt"}
    for flag in sorted(flags):
        assert flag in text, f"help does not mention {flag}"
        assert flag in setup, f"{flag} is in the argument hint but session.py does not take it"
    default = re.search(r'"output_dir": "([^"]+)"', setup).group(1)
    assert f"default `{default}`" in text
    assert "docs/specs" not in text and "docs/recon" not in text
    assert len(text.splitlines()) < 90, "the help has grown; reasons belong in the README"


def test_the_agents_that_check_the_spec_run_on_the_session_model_by_default():
    """The session writes the spec; a pinned alias could put a weaker model in charge of checking it."""
    for name in ("spec-reviewer", "build-reader"):
        head = (PLUGIN / "agents" / f"{name}.md").read_text().split("---")[1]
        assert re.search(r"^model: inherit$", head, re.MULTILINE), f"{name} must default to the session model"
        assert re.search(r"^effort: high$", head, re.MULTILINE)


def test_help_can_be_reached_by_an_agent_and_says_when():
    head = (PLUGIN / "commands" / "help.md").read_text().split("---")[1]
    assert "hide-from-slash-command-tool" not in head and "disable-model-invocation" not in head
    assert "Use when" in head


def test_every_agent_file_is_an_agent_that_is_spawned():
    """A reference document in agents/ is registered as an agent and can be spawned by mistake."""
    assert sorted(p.stem for p in (PLUGIN / "agents").glob("*.md")) == ["build-reader", "researcher", "spec-reviewer"]
