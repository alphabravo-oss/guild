#!/usr/bin/env python3
"""Read a finished trowel build and list what it left for the spec's author.

    amend-brief.py [--root DIR] [--run RUN] [--json OUT]    (OUT defaults to amend-brief.json beside the spec)

A trowel report ends with requirements not met, items a fixer could not or
would not change, and checks that still fail. Some of that is unfinished work,
which another build finishes. The rest is a decision nobody has made: the spec
and the code disagree, a requirement needs a person, a requirement cannot be
checked. /forge:amend puts those decisions to the user and writes the answers
into the spec. This script gathers the facts for it, from files only:

  * the run: the latest finished one whose spec has a forge transcript beside
    it, or the one named with --run;
  * every item under "needs your call", joined to its gap or failure;
  * every requirement not met or not checked, with its clause from the spec
    and the gaps still open against it;
  * the checks that still fail;
  * where the build's code is: its branch, and whether the current checkout
    already contains its last commit;
  * the next free question number in the transcript.

It prints a short summary and writes the whole brief as JSON. Exit 0 with
"found": false when there is no run to amend; 2 on bad arguments.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def git(root: Path, *args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30, check=False)
        return r.returncode, r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def stamp(run: str) -> str:
    m = re.search(r"\d{8}-\d{6}$", run)
    return m.group(0) if m else ""


def pick_run(root: Path, name: str | None) -> tuple[Path | None, str]:
    archive = root / "trowel-archive"
    if name:
        d = archive / name
        return (d, "") if (d / "report.json").is_file() else (None, f"no finished trowel run named {name} under {archive}")
    runs = []
    for rep in archive.glob("*/report.json"):
        state = load(rep.parent / "state.json") or {}
        spec = Path(str(state.get("spec") or ""))
        if spec.is_file() and (spec.parent / "transcript.md").is_file():
            runs.append(rep.parent)
    if not runs:
        return None, f"no finished trowel run of a forge spec under {archive}"
    return max(runs, key=lambda d: stamp(d.name)), ""


def clip(text, limit: int = 1200) -> str:
    text = str(text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + " …"


def brief(root: Path, rdir: Path) -> dict:
    report = load(rdir / "report.json") or {}
    state = load(rdir / "state.json") or {}
    index = load(rdir / "spec-index.json") or {}
    clauses = index.get("clauses") or {}
    spec = Path(str(state.get("spec") or report.get("spec") or ""))
    transcript = spec.parent / "transcript.md"
    gaps = {g.get("id"): g for g in report.get("gaps") or [] if isinstance(g, dict)}
    fails = {f.get("id"): f for f in report.get("failures") or [] if isinstance(f, dict)}

    calls, called = [], set()
    for c in report.get("needs_call") or []:
        item = str(c.get("item", ""))
        called.add(item)
        entry = {"item": item, "outcome": c.get("outcome"), "fixer_says": clip(c.get("note")),
                 **({"parked_in_round": c["parked_in"]} if c.get("parked_in") else {})}
        g, f = gaps.get(item), fails.get(item)
        if g:
            entry.update(about="gap", title=g.get("title", ""), requirement_ids=g.get("requirement_ids") or [],
                         checker_says=clip(g.get("evidence") or g.get("detail")), file=g.get("file", ""), line=g.get("line", 0),
                         clauses={r: clip(clauses.get(r, ""), 800) for r in g.get("requirement_ids") or []})
        elif f:
            entry.update(about="failure", title=f.get("title", ""), output=clip(f.get("detail"), 800))
        else:
            entry.update(about="failure of an earlier round, since gone or renumbered")
        calls.append(entry)

    unmet = []
    for r in report.get("requirements") or []:
        if r.get("status") == "MET":
            continue
        open_gaps = [g for g in (gaps.get(i) for i in r.get("gaps") or []) if g and g.get("status") != "fixed"]
        v = r.get("verdict") or {}
        unmet.append({"id": r.get("id"), "status": r.get("status"), "clause": clip(clauses.get(r.get("id"), ""), 800),
                      "checker_says": clip(v.get("evidence"), 800),
                      "open_gaps": [{"id": g["id"], "title": g.get("title", ""), "in_needs_call": g["id"] in called,
                                     "fixer": (g.get("fixer") or {}).get("outcome")} for g in open_gaps],
                      # Every open gap already under "needs your call": the requirement waits on a decision, not on work.
                      "waits_on_a_decision": bool(open_gaps) and all(g["id"] in called for g in open_gaps)})

    branch = str(state.get("branch") or "")
    head = str(report.get("head") or "")
    has_branch = bool(branch) and git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}")[0] == 0
    code, current = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    contained = bool(head) and git(root, "merge-base", "--is-ancestor", head, "HEAD")[0] == 0
    numbers = [int(n) for n in re.findall(r"^## [QA]-(\d+)", transcript.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)] \
        if transcript.is_file() else []
    return {
        "found": True, "run": report.get("run") or rdir.name, "run_dir": str(rdir), "report": str(rdir / "report.md"),
        "spec": str(spec), "session_dir": str(spec.parent), "transcript": str(transcript) if transcript.is_file() else "",
        "spec_changed_since_build": bool(index.get("sha256")) and spec.is_file() and _sha(spec) != index.get("sha256"),
        "counts": report.get("counts") or {}, "rounds": report.get("rounds"), "total": report.get("total"),
        "code": {"branch": branch, "branch_exists": has_branch, "head": head, "current_branch": current if code == 0 else "",
                 "current_checkout_has_it": contained,
                 # On the build's branch, but its reported last commit is not here: the branch was rebased or rewritten since.
                 "on_its_branch_rewritten": code == 0 and current == branch and not contained},
        "needs_call": calls, "not_met": unmet,
        "failing_checks": [{"id": f.get("id"), "kind": f.get("kind"), "title": f.get("title", ""), "in_needs_call": f.get("id") in called}
                           for f in fails.values()],
        "manual_steps": index.get("manual_steps") or "",
        "next_question": max(numbers, default=0) + 1,
    }


def _sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summary(b: dict) -> str:
    if not b.get("found"):
        return f"Nothing to amend: {b.get('why')}."
    c = b["counts"]
    waiting = sum(1 for r in b["not_met"] if r["waits_on_a_decision"])
    work = len(b["not_met"]) - waiting
    code = b["code"]
    where = ("the current checkout already has the build's code" if code["current_checkout_has_it"]
             else f"you are on the build's branch {code['branch']}, which was rebased or rewritten since the report" if code["on_its_branch_rewritten"]
             else f"the build's code is on branch {code['branch']}" if code["branch_exists"]
             else f"the build's branch {code['branch']} is gone and its last commit {code['head'][:10]} is not in the current checkout")
    return (f"Run {b['run']}: {c.get('MET', 0)} met, {c.get('NOT MET', 0)} not met, {c.get('NOT CHECKED', 0)} not checked, "
            f"after {b['rounds']} rounds in {b['total']}. {len(b['needs_call'])} items need a call; {waiting} unmet requirements wait "
            f"only on those, {work} have work left; {len(b['failing_checks'])} checks still fail. {where[0].upper() + where[1:]}."
            + (" The spec has changed since this build read it." if b["spec_changed_since_build"] else ""))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--run")
    ap.add_argument("--json", dest="out")
    a = ap.parse_args()
    root = Path(a.root)
    rdir, why = pick_run(root, a.run)
    b = brief(root, rdir) if rdir else {"found": False, "why": why}
    out = Path(a.out) if a.out else (Path(b["session_dir"]) / "amend-brief.json" if b.get("found") else None)
    if out:
        out.write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
    print(summary(b))
    if out:
        print(f"Brief: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
