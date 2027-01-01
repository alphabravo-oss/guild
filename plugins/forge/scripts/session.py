#!/usr/bin/env python3
"""Start a forge session: the session directory and the instructions for the run.

    session.py FEATURE_NAME [--context FILE] [--output-dir DIR] [--prompt TEXT]
               [--focus DIRS] [--max-questions N] [--no-survey] [--first-principles]
               [--standard] [--brownfield] [--greenfield] [--cosmetic]

`forge init` calls create(); run directly, this prints the opening instructions
and exits 1 with the reason on stderr when the arguments are refused.

The words of every instruction live in ../prompts/, one file per phase. This
module only decides which of them a run gets and fills in the session's own
values (`{{NAME}}`). The opening instructions carry the survey and the synthesis,
which run at once; the later phases are written to phases/*.md in the session
directory and read when the run reaches them. The finalization sequence is one
of them, so it is on disk for a resumed or summarized session.

The --context file and the --prompt text are saved whole in the session
directory as context.md and request.md, where every agent can read them.
"""

from __future__ import annotations

import json
import re
import secrets
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPTS = HERE.parent / "prompts"
SLOT_RE = re.compile(r"\{\{([A-Z_]+)\}\}")
VALUE_FLAGS = {"--context": "context_file", "--output-dir": "output_dir", "--max-questions": "max_questions",
               "--prompt": "user_prompt", "--focus": "focus_dirs"}
# Run-plan flags: the planning session reads them from the command line itself
# (plan.md, "Flags fix steps"). Here they are only kept out of the feature name.
PLAN_FLAGS = ("--standard", "--brownfield", "--greenfield", "--cosmetic")
LANGUAGES = (("go.mod", "go"), ("package.json", "javascript/typescript"), ("pyproject.toml", "python"), ("setup.py", "python"),
             ("Cargo.toml", "rust"), ("Package.swift", "swift"))


class Refused(Exception):
    """The arguments cannot start a session; str() is what the user is told."""


def text(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8")


def fill(name: str, values: dict) -> str:
    """A prompt file with each {{NAME}} replaced, in one pass: a value is never searched for more names."""
    return SLOT_RE.sub(lambda m: str(values[m.group(1)]), text(name))


def fill_given(name: str, values: dict) -> str:
    """fill() for a file of optional paragraphs: one that names a value this session does not have is left out."""
    kept = [p for p in text(name).strip("\n").split("\n\n") if all(values[n] for n in SLOT_RE.findall(p))]
    return SLOT_RE.sub(lambda m: str(values[m.group(1)]), "\n\n".join(kept))


def version() -> str:
    """The forge version in plugin.json, or "unknown": a manifest nobody can read does not stop a session."""
    try:
        v = json.loads((HERE.parent / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError, TypeError):
        v = None
    return v if v and isinstance(v, str) else "unknown"


def tag_id(*contents: str) -> str:
    """The id in this session's tags, drawn again while it occurs in what they enclose, so no text can close its own tag."""
    while True:
        drawn = secrets.token_hex(4)
        if not any(drawn in c for c in contents):
            return drawn


def has_tags(path: Path, kind: str) -> bool:
    """Whether an earlier init put the user's text of this kind in this file, which it did exactly when it also saved its copy."""
    return path.is_file() and re.search(rf"^<{kind}-[0-9a-f]{{8}}>$", path.read_text(encoding="utf-8", errors="replace"), re.MULTILINE) is not None


def one_line(value: str) -> str:
    """A value with each line break, and the blanks around it, made one space."""
    return re.sub(r"\s*[\r\n]+\s*", " ", value)


def quoted(value: str) -> str:
    """A value as it stands between the double quotes of a state.md frontmatter line.

    A double quote becomes \\", which forge.py's _front turns back. A backslash
    stays as it is: _front undoes nothing else, and a doubled one would come back
    doubled. A line break becomes a space, because each key is read from one
    line; request.md keeps the --prompt text with its line breaks."""
    return one_line(value).replace('"', '\\"')


def read_context(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def parse(argv: list[str]) -> dict:
    a = {"feature_name": "", "context_file": "", "output_dir": "forge-specs", "max_questions": "0", "user_prompt": "",
         "focus_dirs": "", "no_survey": False, "first_principles": False, "help": False}
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            a["help"] = True
            return a
        if arg in VALUE_FLAGS:
            if i + 1 >= len(argv):
                raise Refused(f"Error: Option '{arg}' needs a value\n\n   Run: /forge:plan --help   to see the supported options")
            a[VALUE_FLAGS[arg]] = argv[i + 1]
            i += 2
            continue
        if arg == "--no-survey":
            a["no_survey"] = True
        elif arg == "--first-principles":
            a["first_principles"] = True
        elif arg in PLAN_FLAGS:
            pass
        elif arg.startswith("-"):
            # Refused, never folded into the feature name: that put the run in the wrong directory.
            raise Refused(f"Error: Unknown option '{arg}'\n\n   Run: /forge:plan --help   to see the supported options")
        else:
            a["feature_name"] = f"{a['feature_name']} {arg}" if a["feature_name"] else arg
        i += 1
    if not a["feature_name"]:
        raise Refused('Error: Feature name is required\n\n   Example: /forge:plan "user authentication"')
    if not a["max_questions"].isdigit():
        raise Refused(f"Error: --max-questions needs a number, got '{a['max_questions']}'")
    return a


def slug(name: str) -> str:
    """The directory name: the last path part without .md, lower case, spaces to dashes, ASCII letters, digits and dashes only."""
    base = name.rstrip("/").rsplit("/", 1)[-1] or name
    if base.endswith(".md") and base != ".md":
        base = base[:-3]
    base = "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in base).replace(" ", "-")
    return re.sub(r"[^A-Za-z0-9-]", "", base)[:60]


def create(root: Path, argv: list[str]) -> dict:
    """Make the session directory and return {"prompt", "dir", paths...}; raise Refused when the arguments are wrong."""
    a = parse(argv)
    if a["help"]:
        return {"help": text("usage.txt")}
    # The name and the focus stand in the prompts without tags, so neither may start a line of its own there.
    name, focus = one_line(a["feature_name"]).strip(), one_line(a["focus_dirs"]).strip()
    out, no_survey = a["output_dir"], a["no_survey"]
    sl = slug(a["feature_name"])
    sdir = f"{out}/{sl}"
    raw = read_context(root / a["context_file"]) if a["context_file"] else None
    context = raw.decode("utf-8", errors="replace").rstrip("\n") if raw is not None else ""
    lang = next((l for f, l in LANGUAGES if (root / f).is_file()), "")
    v = {
        "FEATURE_NAME": name, "FEATURE_SLUG": sl, "OUTPUT_DIR": out, "CONTEXT_FILE": a["context_file"], "CONTEXT_CONTENT": context,
        "SPEC_PATH": f"{sdir}/spec.md", "JSON_PATH": f"{sdir}/spec.json",
        "STATE_PATH": f"{sdir}/state.md", "TRANSCRIPT_PATH": f"{sdir}/transcript.md",
        "SURVEY_DIR": f"{sdir}/survey", "REALITY_PATH": f"{sdir}/reality.md", "PHASE_DIR": f"{sdir}/phases",
        "TIMESTAMP": datetime.now().strftime("%Y-%m-%d"), "STARTED_AT": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "SESSION_DIR": sdir, "TAG_ID": tag_id(context, a["user_prompt"]),
        "CONTEXT_PATH": f"{sdir}/context.md" if raw is not None else "",
        "FORGE_LINE": f"{shlex.quote(str(HERE / 'forge'))} --root {shlex.quote(str(root))} <command> --dir {shlex.quote(sdir)}",
        "MAX_QUESTIONS": a["max_questions"], "USER_PROMPT": a["user_prompt"], "FOCUS_DIRS": focus,
        "NO_SURVEY": "true" if no_survey else "false", "FIRST_PRINCIPLES": "true" if a["first_principles"] else "false",
        "PROJECT_LANG_SHOWN": lang or "unknown (the first look will tell)", "PLUGIN_ROOT": str(HERE.parent),
        "FOCUS_SHOWN": focus or "none given; the run plan picks the target directories",
        "SURVEY_MODE": "off (--no-survey)" if no_survey else "decided by the run plan",
        "MAX_QUESTIONS_SHOWN": a["max_questions"] if int(a["max_questions"]) > 0 else "no limit",
    }

    # What every survey agent is told about the user's context file and --focus. It appears once, in the shared opening.
    v["SCOPE_GUIDANCE"] = fill_given("survey-scope.md", v)
    v["SYNTH_CONTEXT"] = fill_given("synthesize-context.md", v)
    v["USER_INTENT_BLOCK"] = fill("user-intent.md", v).rstrip("\n") if a["user_prompt"] else ""
    v["BEGIN_NOW"] = fill_given("begin-no-survey.md" if no_survey else "begin.md", v)

    # The later phases, read from files when the run reaches each.
    research = (text("research-skipped.md") + text("implicit-facts-no-survey.md")) if no_survey else \
        (fill("research.md", v) + text("implicit-facts.md"))
    interview = text("interview.md")
    if a["first_principles"]:
        interview += text("first-principles.md")
    if raw is not None:
        interview += fill("context.md", v)
        if re.search(r"^## .* Research Context", context, re.MULTILINE):  # research another planning tool already did
            interview += text("prior-research.md")
    spec = fill("finalization.md", v) + text("spec.md") + fill("spec-review.md", v) + text("validate.md")

    # The opening instructions: the survey and the synthesis, the table of phase files, this session's values.
    opening = text("survey-skipped.md") if no_survey else fill("survey.md", v) + fill("synthesize.md", v)
    v["INTERVIEW_PROMPT"] = (opening + fill("phase-files.md", v) + fill("session.md", v)).rstrip("\n")

    base = root / sdir
    (base / "survey").mkdir(parents=True, exist_ok=True)
    (base / "phases").mkdir(exist_ok=True)
    # A second init of the same name starts the session over, so a copy this one was not given is removed with the rest:
    # a survey agent reads whichever of the two files is there, and an old one would hand it another run's request.
    # A file no earlier init wrote is the user's own and stays.
    for rel, content, kind, shown_in in (("context.md", raw, "context", "phases/interview.md"),
                                         ("request.md", a["user_prompt"].encode("utf-8") or None, "request", "start.md")):
        if content is not None:
            (base / rel).write_bytes(content)
        elif has_tags(base / shown_in, kind):
            (base / rel).unlink(missing_ok=True)
    stamp = f"<!-- forge {version()} -->\n"  # /forge:resume and /forge:amend tell an older session by the missing line
    state = {k: x if k == "INTERVIEW_PROMPT" else quoted(x) for k, x in v.items()}
    for rel, body in (("phases/research.md", stamp + research), ("phases/interview.md", stamp + interview), ("phases/spec.md", stamp + spec),
                      ("state.md", fill("state.md", state)),
                      ("transcript.md", fill("transcript.md", v)), ("decisions.md", fill("decisions.md", v))):
        (base / rel).write_text(body, encoding="utf-8")

    banner = ["Forge - Codebase-Aware Specification Engine", "", f"Feature: {name}", f"State: {v['STATE_PATH']}",
              f"Transcript: {v['TRANSCRIPT_PATH']}", f"Output: {v['SPEC_PATH']}", f"JSON: {v['JSON_PATH']}", f"Survey: {v['SURVEY_DIR']}",
              f"Reality: {v['REALITY_PATH']}"]
    if a["context_file"]:
        banner.append(f"Context: {a['context_file']}")
    banner.append(f"Max Questions: {a['max_questions']}" if int(a["max_questions"]) > 0 else "Max Questions: unlimited")
    if no_survey:
        banner.append("Survey: SKIPPED (--no-survey)")
    else:
        banner.append("Survey: decided by the run plan")
        if focus:
            banner.append(f"Focus: {focus}")
    if a["first_principles"]:
        banner.append("Mode: First Principles (challenges assumptions first)")
    if a["user_prompt"]:
        banner.append("Intent: given with --prompt")
    banner += ["", 'Forge researches first, then interviews. Say "done" when finished.', ""]
    return {"prompt": "\n".join(banner) + "\n" + v["INTERVIEW_PROMPT"] + "\n", "dir": sdir, "transcript": v["TRANSCRIPT_PATH"],
            "ledger": f"{sdir}/decisions.md", "spec": v["SPEC_PATH"]}


def main(argv: list[str]) -> int:
    try:
        made = create(Path.cwd(), argv)
    except Refused as e:
        print(e, file=sys.stderr)
        return 1
    sys.stdout.write(made.get("help") or made["prompt"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
