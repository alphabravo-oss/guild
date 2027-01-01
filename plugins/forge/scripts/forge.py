#!/usr/bin/env python3
"""forge's code steps, one command each. Every command prints one JSON line.

    forge init          [--model-option VALUE] FEATURE [the flags of /forge:plan]
    forge status        --dir DIR
    forge answer        --dir DIR [--file JSON]
    forge ledger        --dir DIR [--thing TEXT ...]
    forge size          --dir DIR
    forge review-brief  --dir DIR
    forge review        --dir DIR
    forge appendix      --dir DIR
    forge validate      --dir DIR [--seal]
    forge handoff       --dir DIR [--continue-from RUN]
    forge amend-brief   [--run RUN] [--model-option VALUE]
    forge report        --dir DIR

DIR is the session directory `forge init` names (forge-specs/<slug>). Read
"ok" in the line a command prints: when it is false, "stop" or "error" says
why and nothing was changed.

`answer` is the only way a question and its answer reach transcript.md. It
numbers them, checks every `Replaces` quote against the answer it names, and
writes one line per settled point to decisions.md, so the ledger the interview
looks defaults up in cannot fall behind the transcript.

`init` and `amend-brief` take the plugin's `model` option as the command file
received it (`--model-option`), check it, and keep it for the session;
`review-brief` and `status` print it as `model`, so no prompt has to read the
option. `status` also works out which phase the session is in from the files it
holds, and writes that to state.md for /forge:resume.

`appendix` puts the whole of transcript.md under the spec body as its appendix,
replacing any appendix already there; `validate` does the same before it runs
the gate, so the appendix is never written by hand and never behind. With
--seal, a spec that passes also gets its spec.json, which nobody writes by hand.

`review` checks the reviewer's spec-review.json, numbers the round and keeps a
copy; `review-brief` says whether the next review is a full pass or a re-check
of the last round's flags and of what changed since.

Every command records when it ran in events.jsonl; `report` turns that, the
transcript and the files the agents wrote into report.md: where the time went,
how many questions were asked, what the reviewer found in each round.

Global: --root DIR (the project; default the current directory).
Exit codes: 0 when a JSON line was printed, 2 on a usage error.
"""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LEDGER_LINE_RE = re.compile(r"^- (?P<thing>[^:\n]+): (?P<aspect>.+?) — (?P<holds>.+) — (?P<key>A-(?:AUTO-)?\d+(?:\.[\w.]+)?)\s*$")
NUMBERED_RE = re.compile(r"^\s*(\d+)\.\s+\S", re.MULTILINE)
HEADING_RE = re.compile(r"^##\s+([QA])-(\d+)\b", re.MULTILINE)
AUTO_RE = re.compile(r"^##\s+A-AUTO-(\d+)\b", re.MULTILINE)
REVIEW_N_RE = re.compile(r"^spec-review-(\d+)\.json$")
MODELS = ("opus", "sonnet", "haiku", "fable", "inherit")
APPENDIX_HEAD = ("## Appendix: Interview Transcript (EMBEDDED VERBATIM)\n\n"
                 "> This is the source of truth. Every citation marker in the spec above resolves to an answer block below.\n\n")
STOP = frozenset("the a an of to in on for and or with by is are be it its that this as at from each every any all not no".split())

_vs = None


def vs():
    """validate-spec.py, loaded once: its transcript parser is the one the gate uses."""
    global _vs
    if _vs is None:
        spec = importlib.util.spec_from_file_location("forge_validate_spec", HERE / "validate-spec.py")
        _vs = importlib.util.module_from_spec(spec)
        sys.modules["forge_validate_spec"] = _vs
        spec.loader.exec_module(_vs)
    return _vs


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record(sdir: Path, event: str, **more) -> None:
    with (sdir / "events.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"t": now(), "event": event, **more}) + "\n")


def events(sdir: Path) -> list[dict]:
    p = sdir / "events.jsonl"
    out = []
    for line in p.read_text(encoding="utf-8").splitlines() if p.is_file() else []:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)


def stop(msg: str) -> dict:
    return {"ok": False, "stop": msg.strip()}


def err(msg: str) -> dict:
    return {"ok": False, "error": msg.strip()}


# --------------------------------------------------------------- model option

def model_option(raw: str | None) -> tuple[str, str]:
    """(the model to pass at a steerable spawn, how the option arrived).

    The option reaches a command file as text. Empty is an unset option; a
    `${...}` placeholder still in place means nothing substituted it (the
    option is not declared in this build). Both give "", which is "pass no
    model parameter". Anything outside MODELS raises ValueError."""
    v = (raw or "").strip()
    if not v:
        return "", "unset"
    if v.startswith("${"):
        return "", "not substituted"
    if v not in MODELS:
        raise ValueError(f'forge model option: "{v}" is not an accepted value. Accepted values are: {", ".join(MODELS)}.')
    return v, v


def take_model_option(rest: list[str]) -> tuple[list[str], str | None]:
    """`--model-option VALUE` taken out of an argument list."""
    if "--model-option" not in rest:
        return rest, None
    i = rest.index("--model-option")
    return rest[:i] + rest[i + 2:], (rest[i + 1] if i + 1 < len(rest) else "")


def spawn_model(sdir: Path) -> str:
    """The model the session's steerable spawns take: what the latest init or amend recorded."""
    for e in reversed(events(sdir)):
        if e.get("event") in ("init", "amend") and "model" in e:
            return e["model"]
    return ""


def spawn_line(agent: str, model: str) -> str:
    return f"spawning {agent} with model={model}" if model else f"spawning {agent} with no model parameter (option unset)"


# ----------------------------------------------------------------------- init

def cmd_init(root: Path, rest: list[str]) -> dict:
    import session
    rest, raw = take_model_option(rest)
    try:
        model, how = model_option(raw)
    except ValueError as e:
        return stop(str(e))
    here = Path.cwd()
    os.chdir(root)  # the session's paths are relative to the project
    try:
        made = session.create(root, rest)
    except session.Refused as e:
        return stop(str(e))
    finally:
        os.chdir(here)
    if "help" in made:
        return stop(made["help"])
    sdir = root / made["dir"]
    (sdir / "start.md").write_text(made.pop("prompt"), encoding="utf-8")
    record(sdir, "init", args=rest, model=model, model_option=how)
    return {"ok": True, **made, "read": f"{made['dir']}/start.md", "model": model, "model_option": how}


# --------------------------------------------------------------------- status

def _front(sdir: Path, key: str) -> str:
    """One value from state.md's frontmatter, or "".

    A quoted value is read whole: `\\"` inside it is a double quote and a `#` is
    text. An unquoted one ends at ` #` or at the end of the line."""
    p = sdir / "state.md"
    m = re.search(rf"^{key}:[ \t]*(.*)$", p.read_text(encoding="utf-8"), re.MULTILINE) if p.is_file() else None
    if not m:
        return ""
    # The second alternative reads a value whose inner quotes were not escaped, as sessions up to 4.17.0 wrote it.
    quoted = re.match(r'"((?:\\"|[^"])*|.*)"[ \t]*(?:#.*)?$', m.group(1))
    return quoted.group(1).replace('\\"', '"') if quoted else re.split(r"(?:^|\s)#", m.group(1), maxsplit=1)[0].strip()


def max_questions(sdir: Path) -> int:
    v = _front(sdir, "max_questions") or _front(sdir, "max_iterations")
    return int(v) if v.isdigit() else 0


def questions_asked(text: str) -> int:
    return sum(1 for q, n in HEADING_RE.findall(text) if q == "Q" and int(n) > 0)


def phase_of(sdir: Path) -> str:
    """The phase a session is in, from the files it holds."""
    if (sdir / "spec.md").is_file():
        return "R4_VALIDATE" if review_state(sdir)["passed"] else "R3_SPEC"
    t = sdir / "transcript.md"
    if t.is_file() and re.search(r"^##\s+A-(?:AUTO-)?\d+", t.read_text(encoding="utf-8"), re.MULTILINE):
        return "R2_INTERVIEW"
    if (sdir / "reality.md").is_file():
        return "R1_5_RESEARCH"
    sv = sdir / "survey"
    if sv.is_dir() and any(f.suffix == ".md" and f.name != "run-plan.md" for f in sv.iterdir()):
        return "R1_SYNTHESIZE"
    return "R0_SURVEY"


def mark_phase(sdir: Path) -> str:
    """Work the phase out and keep state.md's `phase:` line in step with it."""
    phase, p = phase_of(sdir), sdir / "state.md"
    if p.is_file():
        old = p.read_text(encoding="utf-8")
        new = re.sub(r'^phase:.*$', f'phase: "{phase}"', old, count=1, flags=re.MULTILINE)
        if new != old:
            p.write_text(new, encoding="utf-8")
    return phase


def cmd_status(sdir: Path) -> dict:
    t = sdir / "transcript.md"
    out = {"ok": True, "phase": mark_phase(sdir), "model": spawn_model(sdir),
           "questions": questions_asked(t.read_text(encoding="utf-8")) if t.is_file() else 0}
    if max_questions(sdir):
        out["max_questions"] = max_questions(sdir)
    return out


# --------------------------------------------------------------------- ledger

def ledger_lines(sdir: Path) -> list[dict]:
    p = sdir / "decisions.md"
    out = []
    for line in p.read_text(encoding="utf-8").splitlines() if p.is_file() else []:
        m = LEDGER_LINE_RE.match(line)
        if m:
            out.append({**m.groupdict(), "line": line})
    return out


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9_]+", text.lower()) if len(w) > 2 and w not in STOP}


def about(lines: list[dict], things: list[str]) -> list[str]:
    """The ledger lines whose thing shares a word with any of `things`."""
    want = [_tokens(t) for t in things]
    return [l["line"] for l in lines if any(w & _tokens(l["thing"]) for w in want)]


def cmd_ledger(sdir: Path, a) -> dict:
    lines = ledger_lines(sdir)
    return {"ok": True, "lines": about(lines, a.thing) if a.thing else [l["line"] for l in lines], "total": len(lines)}


# --------------------------------------------------------------------- answer

def _next(text: str) -> int:
    nums = [int(n) for _, n in HEADING_RE.findall(text)]
    return max(nums) + 1 if nums else 1


def pick(options: list[dict], answer: str) -> tuple[int | None, bool]:
    """(1-based position of the option picked, whether it was the recommended one); (None, False) for an answer in the user's own words.

    The answer is the picked label, or the label followed by the user's note. An
    exact match is looked for before a label that begins the answer, so "Shared
    only" is not taken for an option "Shared"; a label begins an answer only at
    a word's end, so "Not sure" is not taken for an option "No"."""
    labels = [str(o["label"]).strip() for o in options]
    n = next((i for i, l in enumerate(labels, 1) if l == answer), None) or \
        next((i for i, l in enumerate(labels, 1) if re.match(re.escape(l) + r"(?!\w)", answer)), None)
    return n, n is not None and labels[n - 1].endswith("(Recommended)")


def cmd_answer(sdir: Path, a) -> dict:
    src = Path(a.file) if a.file else sdir / "answer.json"
    try:
        d = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        return err(f"cannot read {src}: {e}")
    tpath = sdir / "transcript.md"
    if not tpath.is_file():
        return err(f"no transcript at {tpath}")
    text = tpath.read_text(encoding="utf-8")
    answer = str(d.get("answer") or "").strip()
    if not answer:
        return err('"answer" is empty: give the user\'s answer verbatim (the label they picked, plus any note)')
    auto, boot = bool(d.get("auto")), bool(d.get("bootstrap"))
    question, options = str(d.get("question") or "").strip(), d.get("options") or []
    if not auto:
        if not question:
            return err('"question" is empty: give the question exactly as it was asked')
        if not boot:
            if not options or any(not str(o.get("label") or "").strip() or not str(o.get("description") or "").strip() for o in options):
                return err('"options" needs every option that was presented, each with its "label" and its "description"')

    # Replaces: the quoted words must be the earlier answer's own.
    V = vs()
    answers = V.parse_transcript(text)
    lines = ledger_lines(sdir)
    drop: list[str] = []
    for r in d.get("replaces") or []:
        rid, words = str(r.get("id") or ""), str(r.get("words") or "").strip()
        ans = answers.get(rid)
        if ans is None:
            return err(f"replaces: {rid or '(no id)'} is not an answer in the transcript")
        norm = V.normalize_for_compare(words)
        if len(norm.split()) < V.MIN_REPLACED_WORDS:
            return err(f'replaces: "{words}" is under {V.MIN_REPLACED_WORDS} words; quote the whole sentence or clause of {rid} that no longer holds')
        if norm not in (ans.quotable or ans.normalized_body):
            return err(f'replaces: {rid} does not contain "{words}"; quote it exactly')
        mine = [l for l in lines if l["key"] == rid or l["key"].startswith(rid + ".")]
        line = str(r.get("line") or "")
        if line and line != "keep":
            if line not in [l["key"] for l in mine]:
                return err(f"replaces: no ledger line {line}; {rid} has {', '.join(l['key'] for l in mine) or 'none'}")
            drop.append(line)
        elif mine and line != "keep":
            return err(f'replaces: say which ledger line of {rid} this retires with "line" (or "keep" when none does): '
                       + " | ".join(l["line"] for l in mine))

    # Settles: what goes into the ledger.
    settles = d.get("settles") or []
    for s in settles:
        if any(not str(s.get(k) or "").strip() for k in ("thing", "aspect", "holds")):
            return err('each "settles" entry needs "thing", "aspect" and "holds"')
    if not settles and not str(d.get("nothing_settled") or "").strip():
        return err('"settles" is empty: list each point this answer settled (one per accepted default, one per clause of the picked option), '
                   'or give "nothing_settled" with the reason (the user asked a question back, or chose to change some defaults)')
    numbered = [int(n) for n in NUMBERED_RE.findall(question)]
    if len(numbered) >= 2 and answer.lower().startswith("accept all"):
        missing = sorted(set(numbered) - {int(s["n"]) for s in settles if str(s.get("n") or "").isdigit()})
        if missing:
            return err(f"the user accepted a block of {len(numbered)} defaults; no \"settles\" entry has \"n\" for default {', '.join(map(str, missing))}")

    # Write the transcript block.
    if auto:
        n = max([int(x) for x in AUTO_RE.findall(text)] or [0]) + 1
        aid, qid = f"A-AUTO-{n:03d}", None
    else:
        n = 0 if boot and "## Q-000" not in text else _next(text)
        aid, qid = f"A-{n:03d}", f"Q-{n:03d}"
    tags = d.get("tags") or []
    head = f"## {aid}" + (f" [{', '.join(tags)}]" if tags else "") + (f" ({d['label']})" if d.get("label") else "")
    block = ""
    if d.get("preface"):
        block += f"> {str(d['preface']).strip()}\n\n"
    if qid:
        block += f"## {qid}\n**Question:** {question}\n**Options presented:**\n"
        block += "".join(f"- {str(o['label']).strip()} — {str(o.get('description') or '').strip()}\n" for o in options) or "- (none)\n"
        block += "\n"
    block += f"{head}\n{answer}\n"
    block += "".join(f'**Replaces:** {r["id"]} — "{str(r["words"]).strip()}"\n' for r in d.get("replaces") or [])
    tpath.write_text(text.rstrip("\n") + "\n\n" + block + "\n", encoding="utf-8")

    # Write the ledger: retired lines out, this answer's lines in.
    lpath = sdir / "decisions.md"
    kept = [l for l in (lpath.read_text(encoding="utf-8").splitlines() if lpath.is_file() else [])
            if not (LEDGER_LINE_RE.match(l) and LEDGER_LINE_RE.match(l).group("key") in drop)]
    used, added = {l["key"] for l in lines}, []
    for i, s in enumerate(settles, 1):
        base = f"{aid}.{s['n']}" if str(s.get("n") or "").isdigit() else f"{aid}.{i}"
        key, k = base, 2
        while key in used:
            key, k = f"{base}.{k}", k + 1
        used.add(key)
        flat = lambda v: " ".join(str(v).split())
        added.append(f"- {flat(s['thing']).replace(':', ' -')}: {flat(s['aspect'])} — {flat(s['holds'])} — {key}")
    lpath.write_text("\n".join(kept + added) + "\n", encoding="utf-8")

    same = [l for l in about([l for l in lines if l["key"] not in drop], [s["thing"] for s in settles])]
    offered = [] if auto or boot else options  # an entry nobody was asked about has no options and no pick
    picked, recommended = pick(offered, answer)
    record(sdir, "answer", a=aid, block=len(numbered) >= 2, auto=auto or boot, replaces=len(d.get("replaces") or []), settled=len(added),
           options=len(offered), picked=picked, picked_recommended=recommended)
    out = {"ok": True, "a": aid, "ledger_added": len(added), "ledger_removed": len(drop)}
    if qid:
        out["q"] = qid
    cap = max_questions(sdir)
    if cap and qid and not (sdir / "spec.md").is_file():
        asked = questions_asked(tpath.read_text(encoding="utf-8"))
        out["questions"], out["max_questions"] = asked, cap
        if asked >= cap:
            out["limit_reached"] = True
            out["limit"] = ("the --max-questions limit is reached: ask no further interview question; "
                            "say so and ask the user whether to finalize or to go on past the limit")
    if same:
        out["same_thing"] = same
        out["check"] = "earlier ledger lines about the same things; if one cannot hold beside this answer, ask the user which holds"
    return out


# ----------------------------------------------------------------------- size

def cmd_size(root: Path, sdir: Path) -> dict:
    out = sdir / "spec-size.json"
    p = run([sys.executable, str(HERE / "spec-size.py"), str(sdir / "spec.md"), "--root", str(root), "--json", str(out)], root)
    if p.returncode != 0:
        return err(p.stderr or p.stdout)
    size = json.loads(out.read_text(encoding="utf-8"))
    record(sdir, "size", requirements=size.get("requirements"), fits=size.get("fits"))
    return {"ok": True, "line": p.stdout.strip(), "file": str(out), **{k: size.get(k) for k in ("requirements", "new", "fits", "new_times_budget") if k in size}}


# --------------------------------------------------------------------- review

def _rounds(sdir: Path) -> list[int]:
    return sorted(int(m.group(1)) for f in sdir.iterdir() if (m := REVIEW_N_RE.match(f.name)))


def _body(sdir: Path) -> str:
    p = sdir / "spec.md"
    return vs().split_spec_body_appendix(p.read_text(encoding="utf-8"))[0] if p.is_file() else ""


def _answer_ids(sdir: Path) -> list[str]:
    p = sdir / "transcript.md"
    return re.findall(r"^##\s+(A-(?:AUTO-)?\d+)\b", p.read_text(encoding="utf-8"), re.MULTILINE) if p.is_file() else []


def _round(sdir: Path, n: int) -> dict:
    p = sdir / "review" / f"round-{n}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def review_state(sdir: Path) -> dict:
    """Where the review stands: the last round, and whether the spec has passed.

    A spec has passed only when its last round was a full pass with no flags.
    A re-check that comes back clean is followed by one more full pass: the
    re-check read only what changed, and the spec is about to be sealed."""
    rounds = _rounds(sdir)
    if not rounds:
        return {"rounds": 0, "passed": False, "next": "full"}
    last = _round(sdir, rounds[-1])
    if not last:  # a round from before rounds recorded their mode: every one was a full pass
        last = {"mode": "full", "verdict": json.loads((sdir / f"spec-review-{rounds[-1]}.json").read_text(encoding="utf-8")).get("verdict")}
    if last.get("verdict") == "block":
        return {"rounds": rounds[-1], "passed": False, "next": "recheck"}
    return {"rounds": rounds[-1], "passed": last.get("mode", "full") == "full", "next": "full"}


def cmd_review_brief(sdir: Path) -> dict:
    """Full pass, or a re-check of the last blocked round."""
    brief, diff = sdir / "review-brief.json", sdir / "review-diff.txt"
    st = review_state(sdir)
    model = spawn_model(sdir)
    n = st["rounds"] + 1
    snap = sdir / "review" / f"spec-{st['rounds']}.md"
    if st["next"] == "full" or not snap.is_file():
        diff.unlink(missing_ok=True)
        brief.write_text(json.dumps({"mode": "full", "round": n}) + "\n", encoding="utf-8")
        out = {"ok": True, "mode": "full", "round": n, "model": model, "spawn": spawn_line("spec-reviewer", model)}
        if st["rounds"] and st["next"] == "full" and not st["passed"]:
            out["why"] = "the re-check passed; one full pass over the whole spec confirms it before it is sealed"
        return out
    last = json.loads((sdir / f"spec-review-{st['rounds']}.json").read_text(encoding="utf-8"))
    seen = set(_round(sdir, st["rounds"]).get("answers", []))
    new = [i for i in _answer_ids(sdir) if i not in seen]
    diff.write_text("".join(difflib.unified_diff(snap.read_text(encoding="utf-8").splitlines(True), _body(sdir).splitlines(True),
                                                 f"spec.md (round {st['rounds']})", "spec.md (now)", n=2)), encoding="utf-8")
    b = {"mode": "recheck", "round": n, "previous_flags": last.get("flags", []), "new_answers": new, "diff": str(diff)}
    brief.write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "mode": "recheck", "round": n, "brief": str(brief), "previous_flags": len(b["previous_flags"]), "new_answers": new,
            "model": model, "spawn": spawn_line("spec-reviewer", model)}


# ------------------------------------------------------------------- appendix

def write_appendix(sdir: Path) -> dict:
    """Put the whole transcript under the spec body as its appendix, replacing any appendix already there."""
    spec, t = sdir / "spec.md", sdir / "transcript.md"
    if not spec.is_file():
        return err(f"no spec at {spec}: write the spec body first")
    if not t.is_file():
        return err(f"no transcript at {t}")
    old = spec.read_text(encoding="utf-8")
    body = re.sub(r"\n-{3,}[ \t]*$", "", vs().split_spec_body_appendix(old)[0].rstrip()).rstrip()
    new = body + "\n\n---\n\n" + APPENDIX_HEAD + t.read_text(encoding="utf-8").strip("\n") + "\n"
    if new != old:
        spec.write_text(new, encoding="utf-8")
    return {"ok": True, "spec": str(spec), "answers": len(_answer_ids(sdir)), "changed": new != old}


def cmd_appendix(sdir: Path) -> dict:
    out = write_appendix(sdir)
    if out["ok"]:
        record(sdir, "appendix", answers=out["answers"])
    return out


def cmd_review(root: Path, sdir: Path) -> dict:
    rj = sdir / "spec-review.json"
    p = run([sys.executable, str(HERE / "validate_spec_review.py"), str(rj), str(sdir / "transcript.md")], root)
    if p.returncode != 0:
        fails = [l[6:] for l in (p.stdout + p.stderr).splitlines() if l.startswith("FAIL: ")]
        return {"ok": False, "error": "the reviewer's file was refused; fix it or spawn the reviewer again", "failures": fails or [(p.stdout + p.stderr).strip()]}
    review = json.loads(rj.read_text(encoding="utf-8"))
    n = (_rounds(sdir) or [0])[-1] + 1
    brief = sdir / "review-brief.json"
    b = json.loads(brief.read_text(encoding="utf-8")) if brief.is_file() else {}
    mode = b.get("mode", "full") if b.get("round") == n else "full"  # no brief for this round: it was a full pass
    shutil.copyfile(rj, sdir / f"spec-review-{n}.json")
    (sdir / "review").mkdir(exist_ok=True)
    (sdir / "review" / f"spec-{n}.md").write_text(_body(sdir), encoding="utf-8")
    (sdir / "review" / f"round-{n}.json").write_text(json.dumps({"mode": mode, "verdict": review.get("verdict"), "answers": _answer_ids(sdir)}), encoding="utf-8")
    brief.unlink(missing_ok=True)
    flags = review.get("flags", [])
    record(sdir, "review", round=n, mode=mode, verdict=review.get("verdict"), flags=len(flags), cites=[f.get("citation") for f in flags])
    st = review_state(sdir)
    out = {"ok": True, "round": n, "mode": mode, "verdict": review.get("verdict"), "flags": flags, "passed": st["passed"]}
    if not st["passed"]:
        out["next"] = ("ask the user about every flag, regenerate the spec, then review again (a re-check)" if flags else
                       "the re-check is clean; run review-brief and one full pass over the whole spec before validating")
    return out


# ------------------------------------------------------------------- validate

def write_json(root: Path, sdir: Path) -> dict:
    """Write spec.json beside the sealed spec; returns what the command's line says about it.

    The values come from state.md and, on an amend, where state.md is gone, from
    the spec.json already there. OSError when the file cannot be written."""
    p = sdir / "spec.json"
    try:
        old = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = None
    old = old if isinstance(old, dict) else {}
    new = {"feature": _front(sdir, "feature_name") or str(old.get("feature") or ""),
           "spec_type": _front(sdir, "spec_type") or str(old.get("spec_type") or "")}
    missing = [k for k, v in new.items() if not v]
    if len(missing) == 2:
        return {"json": None, "note": "spec.json was not written: neither state.md nor an existing spec.json gave the feature and the spec_type"}
    delta = next((f for f in (sdir / "flow-delta.json", sdir / "survey" / "flow-delta.json") if f.is_file()), None)
    if delta:
        new["flow_delta_path"] = os.path.relpath(delta.resolve(), root)
    # Written beside and moved into place: on an amend the old file is the only source of the values, so a failed write must not empty it.
    tmp = sdir / "spec.json.tmp"
    try:
        tmp.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(p)
    finally:
        tmp.unlink(missing_ok=True)
    # One value known is enough to write the file: the handoff needs the name even when nobody set the type. The line says what is empty.
    return {"json": os.path.relpath(p.resolve(), root),
            **({"note": f"{missing[0]} is empty in spec.json: neither state.md nor an existing spec.json gave it"} if missing else {})}


def cmd_validate(root: Path, sdir: Path, seal: bool) -> dict:
    st = review_state(sdir)
    if seal and st["rounds"] and not st["passed"]:
        return stop(f"the spec is not sealed: review round {st['rounds']} did not end in a clean full pass. "
                    f"Run review-brief and the reviewer again (next: a {'re-check' if st['next'] == 'recheck' else 'full pass'}).")
    if (sdir / "spec.md").is_file() and (sdir / "transcript.md").is_file():
        write_appendix(sdir)  # the appendix is the transcript as it stands now, whatever was asked since the body was written
    p = run([sys.executable, str(HERE / "validate-spec.py"), str(sdir / "spec.md"), str(sdir / "transcript.md"), *(["--seal"] if seal else [])], root)
    out = p.stdout + p.stderr
    fails = [m.group(1) for m in re.finditer(r"^  \d+\. (.+)$", out, re.MULTILINE)]
    warns = [m.group(1) for m in re.finditer(r"^  - (.+)$", out, re.MULTILINE)]
    record(sdir, "validate", ok=p.returncode == 0, failures=len(fails))
    if p.returncode == 0:
        done = {"ok": True, "sealed": "Sealed:" in out, "warnings": warns}
        if not seal:
            return done
        if not done["sealed"]:
            # `ok` true is read as "passed and sealed", so a pass whose seal was not written is not ok, and spec.json waits for the run that seals it.
            why = re.search(r"could not be written: (.+)", out)
            return {**done, **err(f"the spec passed the gate but the seal could not be written to {sdir / 'spec.md'}"
                                  f"{': ' + why.group(1) if why else ''}; fix that and run it again")}
        try:
            return {**done, **write_json(root, sdir)}
        except OSError as e:
            return {**done, **err(f"the spec is sealed but {sdir / 'spec.json'} could not be written: {e}; fix that and run it again")}
    return {"ok": False, "error": "the gate refused the spec; fix every failure and run it again",
            "failures": fails or [out.strip()], "warnings": warns}


# -------------------------------------------------------------------- handoff

def cmd_handoff(root: Path, sdir: Path, a) -> dict:
    cmd = [sys.executable, str(HERE / "build-handoff.py"), str(sdir / "spec.md"), "--root", str(root), "--out", str(sdir / "handoff.md")]
    if (sdir / "spec-size.json").is_file():
        cmd += ["--size-json", str(sdir / "spec-size.json")]
    if a.continue_from:
        cmd += ["--continue-from", a.continue_from]
    p = run(cmd, root)
    if p.returncode != 0:
        return err(p.stderr or p.stdout)
    record(sdir, "handoff")
    return {"ok": True, "file": str(sdir / "handoff.md"), "text": p.stdout}


def cmd_amend_brief(root: Path, a) -> dict:
    try:
        model, how = model_option(a.model_option)
    except ValueError as e:
        return err(str(e))
    p = run([sys.executable, str(HERE / "amend-brief.py"), "--root", str(root), *(["--run", a.run] if a.run else [])], root)
    if p.returncode != 0:
        return err(p.stderr or p.stdout)
    lines = p.stdout.strip().splitlines()
    brief = next((l[7:] for l in lines if l.startswith("Brief: ")), None)
    out = {"ok": True, "summary": " ".join(l for l in lines if not l.startswith("Brief: ")), "brief": brief}
    if brief:
        out["dir"] = str(Path(brief).parent)
        record(Path(brief).parent, "amend", run=a.run or "", model=model, model_option=how)
        out["model"], out["model_option"] = model, how
    return out


# --------------------------------------------------------------------- report

def _t(s: str) -> float:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def _dur(sec: float) -> str:
    m = int(round(sec / 60))
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"


def cmd_report(sdir: Path) -> dict:
    ev = events(sdir)
    # The latest run only: an amend or a second plan starts a new one.
    starts = [i for i, e in enumerate(ev) if e["event"] in ("init", "amend")]
    ev = ev[starts[-1]:] if starts else ev
    text = (sdir / "transcript.md").read_text(encoding="utf-8") if (sdir / "transcript.md").is_file() else ""
    asked = [e for e in ev if e["event"] == "answer" and not e.get("auto")]
    reviews = [e for e in ev if e["event"] == "review"]
    validates = [e for e in ev if e["event"] == "validate"]
    first = lambda name: next((e for e in ev if e["event"] == name), None)
    t0 = _t(ev[0]["t"]) if ev else None
    end = time.time()

    # Phases, from the order the commands ran in.
    marks = [("Survey, synthesis and research", t0)]
    if asked:
        marks.append(("Interview", _t(asked[0]["t"])))
    fin = first("size") or first("review") or first("validate")
    if fin:
        before = [e for e in asked if _t(e["t"]) < _t(fin["t"])]
        if before:
            marks.append(("Writing the spec", _t(before[-1]["t"])))
        if first("size") and reviews and _t(first("size")["t"]) < _t(reviews[0]["t"]):
            marks.append(("Cold read", _t(first("size")["t"])))
    if reviews:
        marks.append(("Spec review", _t(reviews[0]["t"])))
        marks.append(("Validation and handoff", _t(reviews[-1]["t"])))
    elif validates:
        marks.append(("Validation and handoff", _t(validates[0]["t"])))
    marks = [m for m in marks if m[1] is not None]
    phases = []
    for i, (name, start) in enumerate(marks):
        stop_at = marks[i + 1][1] if i + 1 < len(marks) else end
        last = i + 1 == len(marks)
        qs = sum(1 for e in asked if start <= _t(e["t"]) and (_t(e["t"]) < stop_at or last))
        phases.append((name, max(0.0, stop_at - start), qs))

    # Questions and replacements, from the transcript.
    blocks = [e for e in asked if e.get("block")]
    V = vs()
    q_text = {f"A-{m.group(1)}": m.group(2) for m in V.QUESTION_BODY_RE.finditer(text)}
    targets = [m.group(1) for m in V.REPLACES_RE.finditer(V._translate_unicode_chars(text))]
    of_default = sum(1 for t in targets if len(NUMBERED_RE.findall(q_text.get(t, ""))) >= 2)
    after_fin = sum(1 for e in asked if fin and _t(e["t"]) > _t(fin["t"]))

    # Agents, by the files they wrote.
    sv = sdir / "survey"
    files = sorted(f.name for f in sv.iterdir()) if sv.is_dir() else []
    research = [f for f in files if f.startswith("research-")]
    survey = [f for f in files if f.endswith(".md") and f not in research and f != "run-plan.md"]
    cold = sorted(f.name for f in sdir.glob("cold-read*.json"))
    agents = [("survey", len(survey)), ("research", len(research)), ("cold read", len(cold)), ("spec review", len(reviews))]

    L = [f"# Forge run report: {sdir.name}", ""]
    if t0:
        L += [f"Total: **{_dur(end - t0)}**, {len(asked)} questions, {sum(n for _, n in agents)} agent outputs.", ""]
    L += ["## Where the time went", "", "| Phase | Time | Questions |", "|---|---|---|"]
    L += [f"| {n} | {_dur(s)} | {q or ''} |" for n, s, q in phases] or ["| (no commands recorded) | | |"]
    L += ["", "Times run from one forge command to the next, so a phase includes the time you spent answering in it.", ""]
    L += ["## Questions", "",
          f"- {len(asked)} asked: {len(asked) - len(blocks)} individual, {len(blocks)} blocks of defaults.",
          f"- {after_fin} came after the spec was first written (cold read and review).",
          f"- {len(targets)} earlier answers were replaced; {of_default} of those were a default from a block.", ""]
    L += ["## Spec review", ""]
    L += [f"- Round {e['round']} ({'re-check' if e.get('mode') == 'recheck' else 'full pass'}): {e['verdict']}, {e['flags']} flags" + (f" ({', '.join(c for c in e.get('cites', []) if c)})" if e["flags"] else "")
          for e in reviews] or ["- Not run."]
    L += ["", "## Validation", "",
          (f"- {len(validates)} runs of the gate; the first reported {validates[0]['failures']} failures; "
           f"the last {'passed' if validates[-1]['ok'] else 'failed'}." if validates else "- Not run."), ""]
    L += ["## Agents, by the files they wrote", ""] + [f"- {k}: {n}" for k, n in agents] + [""]
    size = first("size")
    if size:
        L += ["## Spec size", "", f"- {size.get('requirements')} requirements; " + ("fits one builder." if size.get("fits") else "over one builder's budget."), ""]
    (sdir / "report.md").write_text("\n".join(L), encoding="utf-8")
    summary = (f"{_dur(end - t0) if t0 else 'no timings'}; {len(asked)} questions ({len(blocks)} blocks of defaults, {after_fin} after the spec was written); "
               f"{len(reviews)} review rounds with {sum(e['flags'] for e in reviews)} flags; {len(targets)} answers replaced, {of_default} of them defaults")
    return {"ok": True, "report": str(sdir / "report.md"), "summary": summary,
            "phases": [{"phase": n, "minutes": round(s / 60), "questions": q} for n, s, q in phases]}


# ----------------------------------------------------------------------- main

def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="forge", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").add_argument("rest", nargs=argparse.REMAINDER)
    for name in ("status", "answer", "ledger", "size", "review-brief", "review", "appendix", "validate", "handoff", "report"):
        s = sub.add_parser(name)
        s.add_argument("--dir", required=True)
        if name == "answer":
            s.add_argument("--file")
        if name == "ledger":
            s.add_argument("--thing", action="append", default=[])
        if name == "validate":
            s.add_argument("--seal", action="store_true")
        if name == "handoff":
            s.add_argument("--continue-from", dest="continue_from")
    amend = sub.add_parser("amend-brief")
    amend.add_argument("--run")
    amend.add_argument("--model-option", dest="model_option")
    return ap


def main(argv: list[str]) -> int:
    # `init` hands everything after it to the setup script, flags included.
    if "init" in argv[:3]:
        i = argv.index("init")
        a = _parser().parse_args(argv[:i] + ["init"])
        a.rest = argv[i + 1:]
    else:
        a = _parser().parse_args(argv)
    root = Path(a.root).resolve()
    if a.cmd == "init":
        out = cmd_init(root, a.rest)
    elif a.cmd == "amend-brief":
        out = cmd_amend_brief(root, a)
    else:
        sdir = Path(a.dir) if Path(a.dir).is_absolute() else root / a.dir
        if not sdir.is_dir():
            out = err(f"no session directory at {sdir}")
        else:
            out = {"answer": lambda: cmd_answer(sdir, a), "ledger": lambda: cmd_ledger(sdir, a), "size": lambda: cmd_size(root, sdir),
                   "review-brief": lambda: cmd_review_brief(sdir), "review": lambda: cmd_review(root, sdir),
                   "validate": lambda: cmd_validate(root, sdir, a.seal), "handoff": lambda: cmd_handoff(root, sdir, a),
                   "report": lambda: cmd_report(sdir), "status": lambda: cmd_status(sdir), "appendix": lambda: cmd_appendix(sdir)}[a.cmd]()
            if a.cmd != "status":
                mark_phase(sdir)
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
