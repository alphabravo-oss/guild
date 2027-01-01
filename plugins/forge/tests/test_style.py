"""The rules of STYLE.md that a program can check, on every file under commands/, prompts/ and agents/.

One case per file, with the file's relative path as the test id, so one file is checked with
`pytest -q tests/test_style.py -k <file name>`. The two files under references/ belong to the deprecated
brownfield run and are not read. The rest of STYLE.md is for the person reviewing a change.
"""

import json
import re
import shutil
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent
REPO = PLUGIN.parent.parent
PROMPT_DIRS = ("commands", "prompts", "agents")

# A plain-text screen: its capital section labels and indented, wrapped lines are its layout.
PLAIN_TEXT = "prompts/usage.txt"

# The edges of a whole word. An underscore ends the word, as in the emphasis _so_ and __so__, unless it joins it to
# another letter or digit, as in NOT_VERBATIM and R0_SURVEY.
START, END = r"(?<![^\W_])(?<![^\W_]_)", r"(?![^\W_])(?!_[^\W_])"

CAPITAL_WORDS = re.compile(START + r"(MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT|NOT|ONLY|STOP|FIRST|AND|OR)" + END)

# Tokens from a closed vocabulary that are capitals by design. They are taken out of a line before its capitals are
# judged, so none is split into one of the words above and a heading may hold one. No others are listed, because a
# name joined by underscores (any other failure name) is one word to the pattern above and an identifier in a
# heading. The two sealing lines are allowed only inside their promise tags.
ALLOWED_TOKENS = (
    "DEPLOYMENT", "SCALE", "RUNTIME", "FRAMEWORK_VERSION", "SECURITY", "NETWORK", "OTHER",
    "ARCH_INVARIANT", "IMPLICIT_FACT",
    "GREENFIELD", "MIGRATION", "BUG_FIX", "REFACTOR",
    "HIGH", "MEDIUM", "LOW",
    "DANGLING_CITATION", "NOT_VERBATIM", "LOCKED_QUOTE_IS_LABEL", "SURVEY_ONLY_REQUIREMENT",
    "UNCITED_ANSWERS", "TYPED_ROW_PARAPHRASE", "TYPED_ROW_BAD_CITATION", "REVIEWER_ORDER_VIOLATION",
    "R0_SURVEY", "R1_SYNTHESIZE", "R1_5_RESEARCH", "R2_INTERVIEW", "R3_SPEC", "R4_VALIDATE",
    "<promise>SPEC FORGED</promise>", "<promise>SPEC AMENDED</promise>",
)
ALLOWED = re.compile("|".join(rf"(?<!\w){re.escape(t)}(?!\w)" for t in ALLOWED_TOKENS))

CODES = re.compile(START + r"(PROBE-01|INTENT-01|TEST-01|[Pp]hase 7|PHASE 7)" + END)
PHASE_LABEL = re.compile(START + r"R(?:-pre|[0-4](?:\.\d+)?)" + END)
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
FENCE = re.compile(r"^[\s>]*(`{3,}|~{3,})([^`]*)$")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*)$")

# Names that keep their own capitals inside a heading: products, Claude Code's tools, short forms, and the one file
# name without a dot. A name that is also an ordinary English word is not here; NAME_IN_USE says when it is a name.
PROPER_NAMES = {"Forge", "Trowel", "Foundry", "Claude", "Git", "GitHub", "Markdown", "Python", "Glob", "Grep", "Bash",
                "I", "README",
                "API", "CLI", "HTTP", "ID", "IDs", "JSON", "MCP", "PRD", "SQL", "UI", "URL", "YAML"}
# "Code" is a name in "Claude Code". Read, Write and Edit are names in a list of tools, and a list is known by a tool
# in it that is no ordinary word: "Grep, Glob and Read" is one, "Read and Write" is not. Anywhere else, use backticks.
_TOOL, _AND = r"(?:Read|Write|Edit|Glob|Grep|Bash)", r"(?:, (?:and |or )?| and | or )"
NAME_IN_USE = re.compile(rf"\bClaude Code\b|\b(?=(?:{_TOOL}{_AND})*(?:Glob|Grep|Bash)\b){_TOOL}(?:{_AND}{_TOOL})+\b")
# Products and commands written in lower case, which may open a heading.
LOWER_CASE_NAMES = {"forge", "trowel", "foundry"}


def prompt_files(root: Path) -> list[Path]:
    """Every file of the three prompt directories. A directory that yields none is an error, not a pass."""
    files = []
    for name in PROMPT_DIRS:
        found = sorted(p for p in (root / name).rglob("*") if p.is_file())
        assert found, f"no prompt files found under {root / name}"
        files += found
    return files


def _heading_problem(title: str) -> str | None:
    """Sentence case: a capital opens the heading, and after that only a name has one.

    Not judged, because their capitals are their own: text in backticks, a {{SLOT}}, an allowed token, an ID such
    as US-001, and any word holding a dot, underscore, leading dash or inner capital, or a slash or digit beside a
    lower-case letter (a file name, a flag, AskUserQuestion). A word such as INPUT/OUTPUT, with a slash or digit and
    no lower-case letter, is no path; it passes only when each part is a name or a number, as in API/CLI. A capital
    after a colon, a full stop, a question mark or a number such as "4." opens a new sentence and passes. Each part
    of a hyphenated word is judged, so "Codebase-Grounded" fails.
    """
    title = NAME_IN_USE.sub("x_", re.sub(r"\{\{\w+\}\}", "x_", CODE_SPAN.sub("x_", title)))
    title = re.sub(r"\b[A-Z]+-(?:NNN|\d+)\b", "x_", ALLOWED.sub("x_", title))
    opens = True
    for raw in title.split():
        word = raw.strip("()[]{}<>\"'*,;:.!?")
        ends = raw.rstrip("\"'*)").endswith((":", ".", "?", "!"))
        if not word or word.isdigit():
            opens = opens or ends
            continue
        if not (re.search(r"[._]|^-|[a-z][A-Z]|[/\d].*[a-z]|[a-z].*[/\d]", word)
                or all(part in PROPER_NAMES or part.isdigit() for part in word.split("/"))
                or (opens and word in LOWER_CASE_NAMES)):
            first, *rest = word.split("-")
            if opens and first[:1].islower() and raw == title.split()[0]:
                return f"heading opens with the lower-case word {word!r}"
            if (first[:1].isupper() and not opens) or (len(first) > 1 and first.isupper()) \
                    or any(part[:1].isupper() for part in rest):
                return f"heading is not in sentence case at {word!r}"
        opens = ends
    return None


def _starts_new_block(line: str) -> bool:
    """Whether a line opens something of its own rather than carrying on the paragraph above it.

    List items, table rows, headings and rules do; so do a line that is only a tag, a comment or a {{SLOT}}, and a
    run-in line, whose opening bold text ends in a colon, a full stop or a question mark. Other bold text does not:
    a wrapped paragraph can break in front of a bold word.
    """
    return bool(re.match(r"""\s*(?:
          (?:[-*+]|\d{1,3}[.)]|[a-z][.)])\s     # list item
        | \|                                    # table row
        | \#{1,6}\s                             # heading
        | (?:-{3,}|\*{3,}|_{3,})\s*$            # rule
        | </?[\w{][^>]*>\s*$ | <!--.*-->\s*$    # a tag or a comment alone
        | \{\{\w+\}\}\s*$                       # a slot alone
        | \*\*[^*]+(?:[:.?]\*\*|\*\*:)          # run-in label
        )""", line, re.VERBOSE))


def _takes_continuation(line: str) -> bool:
    """Whether plain text on the next line would carry this one on: a paragraph, a list item or a run-in line.

    A line that ends in two spaces or a backslash is a line break somebody asked for.
    """
    if line.endswith(("  ", "\\")):
        return False
    alone = re.match(r"\s*(?:\||#{1,6}\s|(?:-{3,}|\*{3,}|_{3,})\s*$|</?[\w{][^>]*>\s*$|<!--.*-->\s*$|\{\{\w+\}\}\s*$)", line)
    return bool(line.strip()) and not alone


def problems(rel: str, text: str) -> list[str]:
    """What the style test holds against one file, each entry opening with the file and the line."""
    lines = text.splitlines()
    body = 0                                                    # index of the first line after the frontmatter
    if lines and lines[0] == "---" and "---" in lines[1:]:
        body = lines.index("---", 1) + 1
    found, fence, previous = [], "", ""

    def report(n: int, what: str) -> None:
        found.append(f"{rel}:{n + 1}: {what}")

    for n, line in enumerate(lines):
        # Everywhere, code fences, backticks and frontmatter included.
        for word in CAPITAL_WORDS.findall(ALLOWED.sub("x_", line)):
            report(n, f"the word {word} in capitals")
        if re.match(r"\s*You are\b", line):
            report(n, "a line that opens with 'You are'")
        if n >= body:                                           # an agent's frontmatter id is a code and stays
            for code in CODES.findall(line):
                report(n, f"the internal code {code}")

        # Outside code fences.
        mark = FENCE.match(line) if n >= body else None
        if fence:
            if mark and mark[1].startswith(fence) and not mark[2].strip():
                fence = ""
            continue
        if mark:
            fence, previous = mark[1], ""
            continue
        for label in PHASE_LABEL.findall(CODE_SPAN.sub("``", line)):
            report(n, f"the phase label {label} outside backticks")
        if n < body or rel == PLAIN_TEXT:
            continue
        heading = HEADING.match(line)
        if heading and (what := _heading_problem(heading[1])):
            report(n, what)
        inner = re.sub(r"^\s*(?:>\s?)+", "", line)              # a quoted paragraph wraps like any other
        if inner.strip() and _takes_continuation(previous) and not _starts_new_block(inner):
            report(n, "a hard-wrapped paragraph: this line carries on the one above")
        previous = inner
    return found


def check(path: Path, root: Path) -> None:
    found = problems(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
    assert not found, "against plugins/forge/STYLE.md:\n" + "\n".join(found)


@pytest.mark.parametrize("path", prompt_files(PLUGIN), ids=lambda p: p.relative_to(PLUGIN).as_posix())
def test_prompt_file_follows_the_style_note(path: Path) -> None:
    check(path, PLUGIN)


# The check itself. Each case adds lines to a copy of a real prompt file and looks at what that adds to its
# problems, so these hold whatever state the file is in.

@pytest.fixture
def copies(tmp_path: Path) -> Path:
    for name in PROMPT_DIRS:
        shutil.copytree(PLUGIN / name, tmp_path / name)
    return tmp_path


def _added(root: Path, rel: str, extra: str) -> list[str]:
    path = root / rel
    before = path.read_text(encoding="utf-8")
    path.write_text(before + "\n\n" + extra + "\n", encoding="utf-8")
    old = problems(rel, before)
    return [p for p in problems(rel, path.read_text(encoding="utf-8")) if p not in old]


@pytest.mark.parametrize("extra, what", [
    ("## THE RULES", "sentence case"),
    ("A paragraph that somebody wrapped\nat the width of an editor.", "hard-wrapped"),
    ("The builder MUST read it.", "MUST in capitals"),
    ("You are the reviewer.", "You are"),
    ("The review at R3.5 comes next.", "label R3.5"),
    ("The reviewer (PROBE-01) reads it.", "PROBE-01"),
])
@pytest.mark.parametrize("rel", ["commands/cleanup.md", "prompts/validate.md", "agents/spec-reviewer.md"])
def test_a_defect_fails_and_names_the_file(copies: Path, rel: str, extra: str, what: str) -> None:
    added = _added(copies, rel, extra)
    assert len(added) == 1 and what in added[0]
    with pytest.raises(AssertionError) as failure:
        check(copies / rel, copies)
    assert added[0] in str(failure.value) and added[0].startswith(rel + ":")


@pytest.mark.parametrize("empty", PROMPT_DIRS)
def test_a_directory_that_yields_no_files_fails(copies: Path, empty: str) -> None:
    shutil.rmtree(copies / empty)
    with pytest.raises(AssertionError, match="no prompt files"):
        prompt_files(copies)


def test_the_files_read_are_the_three_directories_and_not_the_references() -> None:
    read = {p.relative_to(PLUGIN).as_posix() for p in prompt_files(PLUGIN)}
    assert {"commands/help.md", "commands/cleanup.md", PLAIN_TEXT, "agents/researcher.md"} <= read
    assert not [r for r in read if r.startswith("references/")]


@pytest.mark.parametrize("extra", [
    "An older session calls it `R3.5`.",
    "| `R1.75` | implicit facts |",
    "```\nThe review at R3.5 comes next.\n```",
    "   ```text\n   R3.5\n   ```",
])
def test_a_phase_label_in_backticks_or_a_fence_passes(copies: Path, extra: str) -> None:
    assert _added(copies, "commands/resume.md", extra) == []


@pytest.mark.parametrize("label", ["R-pre", "R0", "R1", "R1.5", "R1.75", "R2", "R3", "R3.4", "R3.5", "R4"])
def test_each_phase_label_fails_as_a_whole_word(copies: Path, label: str) -> None:
    added = _added(copies, "commands/resume.md", f"Go on to {label}. Then `{label}`, R0_SURVEY and NF{label}.")
    assert len(added) == 1 and f"the phase label {label} outside" in added[0]


def test_a_label_after_a_closed_fence_fails(copies: Path) -> None:
    added = _added(copies, "commands/resume.md", "```\nR3.5\n```\n\nThen R3.5 runs.")
    assert len(added) == 1 and "label R3.5" in added[0]


@pytest.mark.parametrize("word", "MUST NEVER ALWAYS CRITICAL IMPORTANT NOT ONLY STOP FIRST AND OR".split())
@pytest.mark.parametrize("shape", ["It {} be so.", "Type `{}` here.", "```\n{} this\n```", "A read-{} tool."])
def test_the_eleven_words_fail_in_text_backticks_and_fences(copies: Path, word: str, shape: str) -> None:
    added = _added(copies, "prompts/validate.md", shape.format(word))
    assert len(added) == 1 and f"{word} in capitals" in added[0]


@pytest.mark.parametrize("text", [
    "The API returns JSON with LOW confidence, and you MAY read it.",
    "A failure named NOT_VERBATIM, `REVIEWER_ORDER_VIOLATION` or DANGLING_CITATION.",
    "The status is R4_VALIDATE and the category is OTHER.",
    "Output `<promise>SPEC FORGED</promise>` or `<promise>SPEC AMENDED</promise>`.",
    "Not one of these must stop first, and only or never always.",
])
def test_other_capitals_pass(copies: Path, text: str) -> None:
    assert _added(copies, "prompts/validate.md", text) == []


def test_a_code_in_frontmatter_passes_and_in_a_fence_fails() -> None:
    assert problems("agents/a.md", "---\nid: PROBE-01\n---\n\nReads the spec.\n") == []
    assert len(problems("agents/a.md", "---\nid: PROBE-01\n---\n\n```\nTEST-01\n```\n")) == 1
    assert len(problems("agents/a.md", "Foundry's Phase 7 and INTENT-01.\n")) == 2


def test_capitals_and_labels_in_frontmatter_fail() -> None:
    """Only the codes are read from the body alone: a description is prompt text like any other."""
    assert len(problems("agents/a.md", "---\ndescription: Runs at R3.5, transcript FIRST.\n---\n\nReads.\n")) == 2


@pytest.mark.parametrize("title", [
    "The rules", "Phase: spec review", "If spec_type is MIGRATION", "4. Ask only what only the user can answer",
    "1. Use AskUserQuestion for every question", "Step 1: Ground it in the survey", "Flags of `/forge:plan`",
    "First look (with Grep, Glob and Read; no agents)", "R3_SPEC or R4_VALIDATE", "Output: spec-review.json",
    "forge help", "What Forge and Foundry share", "The JSON format of US-001", "When --no-survey was passed",
    "Decisions settled so far: {{FEATURE_NAME}}", "{{FEATURE_NAME}}",
])
def test_a_heading_in_sentence_case_passes(title: str) -> None:
    assert problems("prompts/a.md", f"## {title}\n") == []


@pytest.mark.parametrize("title", [
    "THE RULES", "The Rules", "Forge Plan Command", "Codebase-Grounded interview", "What you MAY flag",
    "4. Ask Only what the user can answer", "Phase: SPEC", "the rules", "RULES", "A Note on `spec.md`",
])
def test_a_heading_in_any_other_case_fails(title: str) -> None:
    assert len(problems("prompts/a.md", f"## {title}\n")) == 1


def test_a_heading_shown_in_a_fence_keeps_its_case() -> None:
    assert problems("prompts/a.md", "```markdown\n## Global Invariants\n\nA line\nand the next.\n```\n") == []


@pytest.mark.parametrize("text", [
    "- one\n- two\n  - three\n1. four",
    "Patterns:\n- one",
    "| a | b |\n|---|---|\n| c | d |",
    "**Input:** a file.\n**Output:** a line.\n**Then stop.** Nothing follows.",
    "One sentence.\n<context-{{ID}}>\n{{CONTENT}}\n</context-{{ID}}>\nAnother.",
    "## Heading\nText under it.",
    "Asked for.  \nA new line.",
    "> Done.\n>\n> To start again:\n> ```\n> one\n> two\n> ```",
    "Text.\n```\none\ntwo\n```\nMore.",
])
def test_lines_that_are_not_a_wrapped_paragraph_pass(text: str) -> None:
    assert problems("prompts/a.md", text) == []


@pytest.mark.parametrize("text", [
    "- an item that goes\n  on below",
    "- an item that goes\non below",
    "> a quote that goes\n> on below",
    "**Label.** Text that goes\non below.",
    "A paragraph that breaks before\n**a bold word** and goes on.",
    "A paragraph that breaks before\n`code` and goes on.",
])
def test_a_wrapped_paragraph_item_or_quote_fails(text: str) -> None:
    found = problems("prompts/a.md", text)
    assert len(found) == 1 and found[0].startswith("prompts/a.md:2: a hard-wrapped")


def test_usage_txt_keeps_its_layout_and_is_checked_for_the_rest(copies: Path) -> None:
    layout = "DESCRIPTION:\n  Forge reads the code and then\n  asks.\n\n# A HEADING"
    assert _added(copies, PLAIN_TEXT, layout) == []
    for extra, what in [("  It MUST run.", "MUST"), ("  Phase R3.5: review", "R3.5"), ("  PROBE-01", "PROBE-01")]:
        added = _added(copies, PLAIN_TEXT, extra)
        assert len(added) == 1 and what in added[0]


# The note, the pointer to it, and the release.

def test_the_style_note_is_under_80_lines() -> None:
    assert 0 < len((PLUGIN / "STYLE.md").read_text(encoding="utf-8").splitlines()) < 80


def test_agents_md_points_to_the_note_and_the_test_command() -> None:
    text = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    note, command = [line for line in text.splitlines() if line.strip()]        # and it holds nothing else
    assert "plugins/forge/STYLE.md" in note and all(f"plugins/forge/{d}" in note for d in PROMPT_DIRS)
    assert "cd plugins/forge && uv run --with pytest pytest -q" in command


def test_the_manifest_and_the_marketplace_name_one_version() -> None:
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    entry = next(p for p in market["plugins"] if p["name"] == "forge")
    assert manifest["version"] == entry["version"] == "4.18.0"


def test_foundrys_pointer_names_the_appendix_rule_by_what_it_says() -> None:
    text = (REPO / "plugins" / "foundry" / "agents" / "intent-carrier.md").read_text(encoding="utf-8")
    assert "#18" not in text
    assert "leaves the appendix alone" in " ".join(text.split())
