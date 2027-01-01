#!/usr/bin/env python3
"""Write the build handoff for a finished spec: what to paste into a new session.

    build-handoff.py <spec.md> [--root DIR] [--size-json FILE] [--out FILE]

Forge ends with a spec; a builder starts from a command. This script works out
that command, with its flags, from what is on disk:

  * the spec's size against one builder's budget (spec-size.json, or measured now);
  * the spec itself: its type, whether it names UI files, a URL it names;
  * earlier trowel runs under <root>/trowel-archive and foundry runs under
    <root>/foundry-archive: a stopped run of this same spec to resume, the
    flags used before, how many agents split builds here have needed, and
    what those runs reported as needing a person;
  * the working tree, because trowel refuses to start on uncommitted changes.

It prints markdown: one command block per builder that can be pasted as it is,
then the facts each flag came from. Everything in it is read from files; when
something cannot be read it is left out, never guessed. Exit status is 0 unless
the arguments are wrong.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

TROWEL_DEFAULT_ROUNDS = 2
TROWEL_DEFAULT_AGENTS = 60
AGENT_MARGIN = 1.5
UI_SUFFIXES = (".tsx", ".jsx", ".vue", ".svelte", ".html", ".css", ".scss")
_APPENDIX = re.compile(r"^##\s+Appendix:\s*Interview\s+Transcript\b", re.IGNORECASE | re.MULTILINE)
_URL = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?::\d+)?[^\s`\"')>\]]*")
_PATH = re.compile(r"[\w\-][\w.\-]*/[\w./\-]*\.[A-Za-z]{2,6}\b")


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def same_file(a: str, b: Path, root: Path) -> bool:
    if not a:
        return False
    p = Path(a)
    if not p.is_absolute():
        p = root / p
    try:
        return p.resolve() == b.resolve()
    except OSError:
        return False


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path.resolve())


def spec_size(spec: Path, root: Path, size_json: Path | None) -> dict | None:
    if size_json and size_json.is_file():
        size = load_json(size_json)
        if isinstance(size, dict) and "requirements" in size:
            return size
    sizer = Path(__file__).with_name("spec-size.py")
    if not sizer.is_file():
        return None
    out = spec.parent / ".handoff-size.json"
    try:
        subprocess.run([sys.executable, str(sizer), str(spec), "--root", str(root), "--json", str(out)],
                       capture_output=True, text=True, timeout=120, check=False)
        return load_json(out)
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        out.unlink(missing_ok=True)


def trowel_runs(root: Path) -> list[dict]:
    runs = []
    for d in sorted((root / "trowel-archive").glob("*/state.json")):
        state = load_json(d)
        if not isinstance(state, dict):
            continue
        report = load_json(d.parent / "report.json") or {}
        agents = report.get("agents") or {}
        total = agents.get("total")
        if total is None:
            total = sum((v or {}).get("total", 0) for v in (state.get("agent_calls") or {}).values()) or None
        runs.append({
            "run": state.get("run") or d.parent.name,
            "spec": state.get("spec", ""),
            "done": "report" in (state.get("steps_done") or []),
            "last_step": (state.get("steps_done") or ["none"])[-1],
            "mode": (state.get("plan") or {}).get("mode") or report.get("mode"),
            "slices": len((state.get("plan") or {}).get("slices") or {}),
            "max_rounds": state.get("max_rounds"),
            "max_agents": state.get("max_agents"),
            "agents": total,
            "invocations": agents.get("invocations"),
            "counts": report.get("counts") or {},
            "rounds": report.get("rounds"),
            "total": report.get("total"),
            "needs_call": report.get("needs_call") or [],
            "integration": state.get("integration") or {},
        })
    return sorted(runs, key=lambda r: re.findall(r"\d{8}-\d{6}$", r["run"]) or [""])


def foundry_runs(root: Path) -> list[dict]:
    runs = []
    for d in (root / "foundry-archive").glob("*/state.json"):
        state = load_json(d)
        if not isinstance(state, dict):
            continue
        runs.append({"run": d.parent.name, "spec": state.get("spec_path", ""), "phase": state.get("phase"),
                     "ended": bool(state.get("ended_at")), "started_at": state.get("started_at") or "",
                     "max_cycles": state.get("max_cycles"), "temper": bool(state.get("temper")),
                     "nyquist": bool(state.get("nyquist")), "no_ui": bool(state.get("no_ui")),
                     "cycle": state.get("cycle"), "duration": state.get("total_duration")})
    return sorted(runs, key=lambda r: r["started_at"])


def dirty_tree(root: Path) -> list[str] | None:
    try:
        r = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def scope_text(feature: str) -> str:
    """Foundry's scope reaches a shell unquoted by the command, so keep it to plain words."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w .,/\-]", " ", feature)).strip() or "build the spec"


def one_line(text: str, limit: int = 180) -> str:
    text = re.sub(r"\s+", " ", str(text)).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def build(spec: Path, root: Path, size_json: Path | None) -> str:
    text = spec.read_text(encoding="utf-8", errors="replace")
    m = _APPENDIX.search(text)
    body = text[: m.start()] if m else text
    meta = load_json(spec.with_suffix(".json"))
    if not isinstance(meta, dict):  # no file, not JSON, or JSON of another type
        meta = {}
    feature = str(meta.get("feature") or spec.parent.name)
    spec_type = str(meta.get("spec_type") or "")
    spec_rel = rel(spec, root)
    size = spec_size(spec, root, size_json)
    t_runs, f_runs = trowel_runs(root), foundry_runs(root)
    out: list[str] = []
    why_t: list[str] = []
    why_f: list[str] = []

    # ---- trowel ----
    mine = [r for r in t_runs if same_file(r["spec"], spec, root)]
    stopped = [r for r in mine if not r["done"]]
    split_before = [r for r in t_runs if r["mode"] == "split" and r["agents"]]
    over = bool(size) and size.get("fits") is False
    flags: list[str] = []
    if size:
        why_t.append(f"Size: {size.get('requirements')} requirements, about {size.get('new')} new lines against one builder's "
                     f"{(size.get('budget') or {}).get('new', 1500)}. "
                     + ("Over budget, so trowel will plan slices." if over else "Within one builder's budget, so one builder builds it."))
    if over:
        peak = max((r["agents"] for r in split_before), default=0)
        want = max(2 * TROWEL_DEFAULT_AGENTS, int(math.ceil(peak * AGENT_MARGIN / 10.0)) * 10)
        flags.append(f"--max-agents {want}")
        if split_before:
            seen = ", ".join(f"{r['agents']} ({r['run']}, {r['slices']} slices"
                             + (f", cap {r['max_agents']} reached and resumed" if (r["invocations"] or 1) > 1 else "") + ")"
                             for r in split_before[-3:])
            why_t.append(f"`--max-agents {want}`: split builds in this repository used {seen} agent calls; the default cap is "
                         f"{TROWEL_DEFAULT_AGENTS}, and a run that reaches its cap stops fixing and reports.")
        else:
            why_t.append(f"`--max-agents {want}`: a sliced build runs a builder, a checker and fixers per slice; the default cap of "
                         f"{TROWEL_DEFAULT_AGENTS} is sized for one builder. No earlier split build here to measure from.")
    else:
        why_t.append(f"`--max-agents` left at its default ({TROWEL_DEFAULT_AGENTS}).")
    finished = [r for r in t_runs if r["done"] and r["rounds"] is not None]
    if finished:
        last = finished[-1]
        unmet = (last["counts"] or {}).get("NOT MET")
        why_t.append(f"`--max-rounds` left at its default ({TROWEL_DEFAULT_ROUNDS}). The last build here ({last['run']}) ran with "
                     f"`--max-rounds {last['max_rounds']}`, took {last['total']}, and ended with {unmet} of {sum((last['counts'] or {}).values())} requirements not met. "
                     "Raise it if you want more fix rounds before the report; 0 reports without fixing.")
    else:
        why_t.append(f"`--max-rounds` left at its default ({TROWEL_DEFAULT_ROUNDS}); 0 reports without fixing.")

    out.append("## Build this spec\n")
    out.append("Paste one of these into a new session, started in `" + str(root.resolve()) + "`. Each is complete as written.\n")
    out.append("### trowel\n")
    if stopped:
        r = stopped[-1]
        out.append(f"A build of this spec was started and did not finish (`{r['run']}`, last step `{r['last_step']}`). To continue it:\n")
        out.append("```\n/trowel:build --resume " + r["run"] + "\n```\n")
        out.append("A resumed run keeps the rounds and agent cap it started with. To start over instead:\n")
    out.append("```\n/trowel:build " + " ".join([spec_rel] + flags) + "\n```\n")
    done_mine = [r for r in mine if r["done"]]
    if done_mine:
        r = done_mine[-1]
        why_t.append(f"This spec was built before (`{r['run']}`: {json.dumps(r['counts'])}). A new run starts from the current "
                     "commit on a new branch; it does not continue that one.")
    dirty = dirty_tree(root)
    if dirty:
        why_t.append(f"**Before you paste:** trowel will not start with uncommitted changes to tracked files, and there are {len(dirty)} "
                     f"now (first: `{dirty[0].strip()}`). Commit or stash them. Untracked files are left alone.")
    out.extend(f"- {w}" for w in why_t)
    notes = []
    for r in t_runs[-2:]:
        integ = r["integration"]
        if integ.get("command") and integ.get("exists") is False:
            notes.append(f"`{r['run']}`: its integration check `{integ['command']}` did not exist at the start and the build had to write it.")
        for n in r["needs_call"][:1]:
            notes.append(f"`{r['run']}` left for a person ({n.get('item')}, {n.get('outcome')}): {one_line(n.get('note', ''))}")
    if notes:
        out.append("\nWhat earlier builds in this repository left open, in case this spec meets the same thing:\n")
        out.extend(f"- {n}" for n in notes[:4])

    # ---- foundry ----
    paths = {p for p in _PATH.findall(body)}
    ui = sorted(p for p in paths if p.lower().endswith(UI_SUFFIXES))
    urls = sorted(set(_URL.findall(body)))
    fflags = [f"--spec {spec_rel}"]
    if urls:
        fflags.append(f"--url {urls[0]}")
        why_f.append(f"`--url {urls[0]}`: the spec names it" + (f" (it also names {', '.join(urls[1:3])})" if len(urls) > 1 else "")
                     + ". The app must be running there for the browser audit.")
    elif ui:
        why_f.append(f"No `--url`: the spec names UI files (for example `{ui[0]}`) and no local URL. Add `--url <where the app runs>` "
                     "for the browser audit, or `--no-ui` to leave it out.")
    else:
        fflags.append("--no-ui")
        why_f.append("`--no-ui`: the spec names no UI files, so there is nothing for the browser audit.")
    prior = [r for r in f_runs if r["max_cycles"] is not None and r["ended"]] or [r for r in f_runs if r["max_cycles"] is not None]
    if prior:
        last = prior[-1]
        if last["max_cycles"]:
            fflags.append(f"--max-cycles {last['max_cycles']}")
            why_f.append(f"`--max-cycles {last['max_cycles']}`: what the last foundry run here used (`{last['run']}`, reached cycle "
                         f"{last['cycle']}, {last['duration'] or 'duration not recorded'}). Without the flag the verify-fix loop is unbounded.")
        else:
            why_f.append(f"No `--max-cycles`: the last foundry run here (`{last['run']}`) ran unbounded, which is the default.")
        for name in ("temper", "nyquist"):
            if last[name]:
                fflags.append(f"--{name}")
                why_f.append(f"`--{name}`: the last foundry run here used it.")
    else:
        why_f.append("No `--max-cycles`: no earlier foundry run here to take a value from, and the default is unbounded. "
                     "Add `--max-cycles N` to cap the verify-fix loop.")
    if not any(f in " ".join(fflags) for f in ("--temper", "--nyquist")):
        why_f.append("`--temper` (stress testing after the final check) and `--nyquist` (regression tests for verified requirements) "
                     "are off; add them if you want those phases.")
    if spec_type == "MIGRATION":
        why_f.append("The spec is a MIGRATION: foundry reads its source inventory and runs the coverage-diff check.")
    if meta.get("flow_delta_path"):
        why_f.append(f"The spec has a flow delta (`{meta['flow_delta_path']}`), which foundry's packet mode reads; trowel ignores it.")
    unfinished = [r for r in f_runs if same_file(r["spec"], spec, root) and not r["ended"]]
    if unfinished:
        why_f.append(f"A foundry run of this spec is recorded as unfinished (`{unfinished[-1]['run']}`, phase {unfinished[-1]['phase']}); "
                     "`/foundry:resume` continues it.")
    out.append("\n### foundry\n")
    out.append('```\n/foundry:start "' + scope_text(feature) + '" ' + " ".join(fflags) + "\n```\n")
    out.extend(f"- {w}" for w in why_f)
    return "\n".join(out) + "\n"


def after_ok(root: Path, run: str) -> bool:
    """trowel accepts --after RUN only when that run's starting commit is in this checkout's history."""
    base = (load_json(root / "trowel-archive" / run / "state.json") or {}).get("base_commit")
    if not base:
        return False
    try:
        return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", str(base), "HEAD"],
                              capture_output=True, text=True, timeout=30, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def continue_note(root: Path, run: str) -> str:
    """What to do first so a new build keeps what an earlier one built."""
    state = load_json(root / "trowel-archive" / run / "state.json") or {}
    report = load_json(root / "trowel-archive" / run / "report.json") or {}
    branch, head = str(state.get("branch") or ""), str(report.get("head") or "")

    def ok(*args: str) -> bool:
        try:
            return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30, check=False).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    here = subprocess.run(["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()
    if head and ok("merge-base", "--is-ancestor", head, "HEAD") or here == branch:
        first = f"This continues `{run}`: the checkout you are in already has its code, so start the new session here."
    elif branch and ok("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"):
        first = (f"This continues `{run}`. Its code is on branch `{branch}`, which the current checkout does not contain. "
                 f"Check it out (or merge it) first, or the new build starts without that work:\n\n```\ngit checkout {branch}\n```")
    else:
        first = (f"This continues `{run}`, but its branch `{branch}` is gone and its last commit is not in the current checkout. "
                 "Find where that work went before building, or the new build starts without it.")
    left = [f for f in report.get("failures") or [] if isinstance(f, dict)]
    note = "\n\nA new build is a new run: it re-checks every requirement against the code that is there and builds what is missing. "
    note += (f"`--after {run}` makes it measure from that run's starting commit, so a check the earlier run left failing is still reported and fixed"
             if after_ok(root, run) else
             f"That run's starting commit is not in this checkout's history (its branch was rebased or rewritten), so `--after {run}` cannot be "
             "used: the new build measures from where it starts, and a check that already fails there is not reported as new")
    note += (f"; it ended with {len(left)} failing: " + "; ".join(str(f.get("title", ""))[:140] for f in left[:3]) + "."
             if left else ".")
    return first + note + "\n\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec")
    ap.add_argument("--root", default=".")
    ap.add_argument("--size-json", dest="size_json")
    ap.add_argument("--out")
    ap.add_argument("--continue-from", dest="continue_from", help="a finished trowel run whose code the next build keeps")
    args = ap.parse_args()
    spec, root = Path(args.spec), Path(args.root)
    if not spec.is_file():
        print(f"build-handoff: no spec at {spec}", file=sys.stderr)
        return 2
    text = build(spec, root, Path(args.size_json) if args.size_json else None)
    if args.continue_from:
        if after_ok(root, args.continue_from):
            text = re.sub(r"^(/trowel:build (?!--resume)\S+)", rf"\1 --after {args.continue_from}", text, count=1, flags=re.MULTILINE)
        text = text.replace("### trowel\n", "### trowel\n\n" + continue_note(root, args.continue_from), 1)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
