#!/usr/bin/env python3
"""Size a spec against one builder's budget, before anything is built.

    spec-size.py <spec.md> [--root DIR] [--json OUT]

trowel sizes a spec in code before it plans a build (its gates.measure): the
existing paths the spec names, the lines a builder must read in them, and a
new-code estimate from the number of requirements. A spec over that budget is
split into slices, or, when its requirements force one order, built by one
builder that is over budget. Forge runs the same measure at the end of
planning, while the spec can still be changed.

When trowel is installed next to forge its own code does the measuring, so the
numbers are the ones a build will see ("source": "trowel"). Otherwise only the
new-code measure is estimated here, from the requirement IDs the spec defines
("source": "estimate"); the constants below are trowel's and a test keeps them
equal.

Exit status is 0 whether or not the spec fits: the size is information for the
user, not a gate.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# trowel/scripts/gates.py
MAX_ENTRIES = 8
MAX_READ_LOC = 800
MAX_NEW_LOC = 1500
HEADROOM = 1.25
NEW_LOC_PER_REQUIREMENT = 25

# trowel/scripts/common.py ID_TOKEN, and the places spec_index.py counts an ID as defined.
ID_TOKEN = r"[A-Z][A-Z0-9]{0,7}-\d+(?:\.\d+)*"
_LEAD = r"(?:\*\*|__|`|\[)?"
_DEFINITIONS = [
    re.compile(rf"^\s*(?:[-*+]|\d+[.)])\s+{_LEAD}({ID_TOKEN})\b"),
    re.compile(rf"^\s*\|\s*{_LEAD}({ID_TOKEN})\b"),
    re.compile(rf"^#{{2,6}}\s+{_LEAD}({ID_TOKEN})\b"),
]
_APPENDIX = re.compile(r"^##\s+Appendix:\s*Interview\s+Transcript\b", re.IGNORECASE)
_FRONTMATTER = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)


def _version_key(path: Path) -> tuple:
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.\-]", path.name))


def trowel_scripts(plugin_root: Path) -> Path | None:
    """trowel's scripts directory: beside forge in a checkout (plugins/trowel),
    or beside forge's version directory in the plugin cache (trowel/<version>)."""
    beside = plugin_root.parent / "trowel" / "scripts"
    if (beside / "gates.py").is_file():
        return beside
    cache = plugin_root.parent.parent / "trowel"
    if cache.is_dir():
        versions = sorted((d for d in cache.iterdir() if (d / "scripts" / "gates.py").is_file()), key=_version_key)
        if versions:
            return versions[-1] / "scripts"
    return None


def estimate_ids(text: str) -> list[str]:
    """Requirement IDs the spec defines, outside the frontmatter and the transcript appendix."""
    body = _FRONTMATTER.sub("", text, count=1)
    ids: list[str] = []
    fenced = False
    for line in body.splitlines():
        if _APPENDIX.match(line):
            break
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced:
            continue
        for pattern in _DEFINITIONS:
            m = pattern.match(line)
            if m and m.group(1).split("-")[0] not in ("A", "Q") and m.group(1) not in ids:
                ids.append(m.group(1))
                break
    return ids


def measure(spec: Path, root: Path, plugin_root: Path) -> dict:
    text = spec.read_text(encoding="utf-8")
    scripts = trowel_scripts(plugin_root)
    if scripts is not None:
        sys.path.insert(0, str(scripts))
        try:
            import gates  # type: ignore
            import spec_index  # type: ignore

            index = spec_index.index_text(text)
            try:
                rel = str(spec.resolve().relative_to(root.resolve()))
            except ValueError:
                rel = ""
            m = gates.measure(root, text, index, rel)
            return {"source": "trowel", "requirements": len(index["ids"]), "entries": m["entries"], "read": m["read"],
                    "new": m["new"], "paths": m["paths"], "fits": m["fits"], "budget": m["budget"]}
        except Exception as exc:  # an older or newer trowel with another interface: estimate instead
            note = f"trowel at {scripts} could not measure the spec ({type(exc).__name__}: {exc})"
        finally:
            sys.path.remove(str(scripts))
    else:
        note = "trowel is not installed beside forge"
    ids = estimate_ids(text)
    new = NEW_LOC_PER_REQUIREMENT * len(ids)
    return {"source": "estimate", "note": note + "; only the new-code measure is estimated", "requirements": len(ids),
            "entries": None, "read": None, "new": new, "paths": [], "fits": new <= MAX_NEW_LOC * HEADROOM,
            "budget": {"entries": MAX_ENTRIES, "read": MAX_READ_LOC, "new": MAX_NEW_LOC, "headroom": HEADROOM}}


def with_ratios(size: dict) -> dict:
    """How many times over the budget (with headroom) each measure is; 1.0 is the limit."""
    b = size["budget"]
    over = {k: round(size[k] / (b[k] * b["headroom"]), 2) for k in ("entries", "read", "new") if size.get(k) is not None}
    size["times_budget"] = over
    size["new_times_budget"] = over.get("new", 0)
    return size


def summary(size: dict) -> str:
    b = size["budget"]
    parts = [f"{size['requirements']} requirements, about {size['new']} new lines (one builder: {b['new']})"]
    if size.get("entries") is not None:
        parts.append(f"{size['entries']} named paths (one builder: {b['entries']})")
        parts.append(f"{size['read']} lines to read in them (one builder: {b['read']})")
    verdict = "fits one builder" if size["fits"] else "is over one builder's budget, so a build will plan slices"
    src = "measured by trowel" if size["source"] == "trowel" else "estimated"
    return f"Spec size ({src}): " + "; ".join(parts) + f". It {verdict}."


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("spec")
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", dest="out")
    args = ap.parse_args(argv[1:])
    spec = Path(args.spec)
    if not spec.is_file():
        print(f"spec-size: no such spec: {spec}", file=sys.stderr)
        return 2
    size = with_ratios(measure(spec, Path(args.root), Path(__file__).resolve().parent.parent))
    if args.out:
        Path(args.out).write_text(json.dumps(size, indent=2) + "\n", encoding="utf-8")
    print(summary(size))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
