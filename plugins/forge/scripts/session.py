#!/usr/bin/env python3
"""Start a forge session: the session directory and the instructions for the run.

    session.py FEATURE_NAME [--context FILE] [--output-dir DIR] [--prompt TEXT]
               [--focus DIRS] [--max-questions N] [--no-survey] [--first-principles]
               [--standard] [--brownfield] [--greenfield] [--cosmetic]

`forge init` calls create(); run directly, this prints the opening instructions
and exits 1 with the reason on stderr when the arguments are refused.

The words of every instruction live in ../prompts/, one file per phase. This
module only decides which of them a run gets and fills in the session's own
values (`{{NAME}}`). The opening instructions carry R0 and R1, which run at
once; the later phases are written to phases/*.md in the session directory and
read when the run reaches them. The finalization sequence is one of them, so it
is on disk for a resumed or summarized session.
"""

from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPTS = HERE.parent / "prompts"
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
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: str(values[m.group(1)]), text(name))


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


def head(s: str, n: int) -> str:
    return "\n".join(s.split("\n")[:n]).rstrip("\n")


def create(root: Path, argv: list[str]) -> dict:
    """Make the session directory and return {"prompt", "dir", paths...}; raise Refused when the arguments are wrong."""
    a = parse(argv)
    if a["help"]:
        return {"help": text("usage.txt")}
    name, out, no_survey = a["feature_name"], a["output_dir"], a["no_survey"]
    sl = slug(name)
    sdir = f"{out}/{sl}"
    ctx_path = root / a["context_file"] if a["context_file"] else None
    context = ctx_path.read_text(encoding="utf-8", errors="replace").rstrip("\n") if ctx_path and ctx_path.is_file() else ""
    lang = next((l for f, l in LANGUAGES if (root / f).is_file()), "")
    v = {
        "FEATURE_NAME": name, "FEATURE_SLUG": sl, "OUTPUT_DIR": out, "CONTEXT_FILE": a["context_file"], "CONTEXT_CONTENT": context,
        "SPEC_PATH": f"{sdir}/spec.md", "JSON_PATH": f"{sdir}/spec.json", "PROGRESS_PATH": f"{sdir}/progress.txt",
        "STATE_PATH": f"{sdir}/state.md", "TRANSCRIPT_PATH": f"{sdir}/transcript.md",
        "SURVEY_DIR": f"{sdir}/survey", "REALITY_PATH": f"{sdir}/reality.md", "PHASE_DIR": f"{sdir}/phases",
        "TIMESTAMP": datetime.now().strftime("%Y-%m-%d"), "STARTED_AT": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "FORGE_CMD": str(HERE / "forge"), "MAX_QUESTIONS": a["max_questions"], "USER_PROMPT": a["user_prompt"], "FOCUS_DIRS": a["focus_dirs"],
        "NO_SURVEY": "true" if no_survey else "false", "FIRST_PRINCIPLES": "true" if a["first_principles"] else "false",
        "PROJECT_LANG_SHOWN": lang or "unknown (the first look will tell)", "PLUGIN_ROOT": str(HERE.parent),
        "FOCUS_SHOWN": a["focus_dirs"] or "none given; the run plan picks the target directories",
        "SURVEY_MODE": "off (--no-survey)" if no_survey else "decided by the run plan",
        "MAX_QUESTIONS_SHOWN": a["max_questions"] if int(a["max_questions"]) > 0 else "no limit",
    }

    # What every survey agent is told about the user's context file and --focus. It appears once, in the shared opening.
    scope = ""
    if context:
        scope = ("\nThe user supplied this description of the work. Survey the code it concerns and skip\n"
                 "unrelated packages:\n\n--- CONTEXT SUMMARY ---\n" + head(context, 200) + "\n--- END CONTEXT SUMMARY ---\n")
    if a["focus_dirs"]:
        scope += (f"\nFocus directories: {a['focus_dirs']}. Spend most of your time in these; look outside them only for\n"
                  "what they depend on and the patterns they follow.\n")
    v["SCOPE_GUIDANCE"] = scope
    v["SYNTH_CONTEXT"] = ("\n### Feature Context\n\nThe user provided a context file describing what they want to build. Use this to PRIORITIZE\n"
                          "your synthesis — highlight the parts of the codebase most relevant to this feature and\n"
                          "deprioritize areas that don't apply.\n\n--- FEATURE CONTEXT ---\n" + head(context, 300) +
                          "\n--- END FEATURE CONTEXT ---\n") if context else ""
    v["USER_INTENT_LINE"] = f"- **User Intent:** {a['user_prompt']}" if a["user_prompt"] else ""
    v["USER_INTENT_BLOCK"] = fill("user-intent.md", v).rstrip("\n") if a["user_prompt"] else ""
    if no_survey:
        v["BEGIN_NOW"] = ("The survey, the request trace and research are off (--no-survey). Do the first look in the command's RUN PLAN "
                          "section for the spec type and the pre-divided-work check. Then read "
                          f"`{v['PHASE_DIR']}/research.md` and go on to R1.75 and the interview.")
    else:
        v["BEGIN_NOW"] = ("Start with the run plan: the first look in the command's RUN PLAN section. It decides whether the survey runs, "
                          "over which directories and with how many agents. Spawn no agent before the run plan is written."
                          + (f"\n\nThe user gave these focus directories; they are the target unless the first look shows otherwise: {a['focus_dirs']}"
                             if a["focus_dirs"] else ""))

    # The later phases, read from files when the run reaches each.
    research = (text("research-skipped.md") + text("implicit-facts-no-survey.md")) if no_survey else \
        (fill("research.md", v) + text("implicit-facts.md"))
    interview = text("interview.md")
    if a["first_principles"]:
        interview += text("first-principles.md")
    if context:
        interview += fill("context.md", v)
        if re.search(r"^## .* Research Context", context, re.MULTILINE):  # research another planning tool already did
            interview += text("prior-research.md")
    spec = fill("finalization.md", v) + text("spec.md") + fill("spec-review.md", v) + text("validate.md")

    # The opening instructions: R0 and R1, the table of phase files, this session's values.
    opening = text("survey-skipped.md") if no_survey else fill("survey.md", v) + fill("synthesize.md", v)
    v["INTERVIEW_PROMPT"] = (opening + fill("phase-files.md", v) + fill("session.md", v)).rstrip("\n")

    base = root / sdir
    (base / "survey").mkdir(parents=True, exist_ok=True)
    (base / "phases").mkdir(exist_ok=True)
    for rel, body in (("phases/research.md", research), ("phases/interview.md", interview), ("phases/spec.md", spec),
                      ("state.md", fill("state.md", v)),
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
        if a["focus_dirs"]:
            banner.append(f"Focus: {a['focus_dirs']}")
    if a["first_principles"]:
        banner.append("Mode: First Principles (challenges assumptions first)")
    if a["user_prompt"]:
        banner.append(f"Intent: {a['user_prompt']}")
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
