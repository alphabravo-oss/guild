"""Config-surface tests for plugins/forge/commands/plan.md.

Forge ships no MCP server, so its `model` option reaches it as text
substituted into a command file. The command hands that text to code
(`forge init --model-option '${user_config.model}'`, and the same on
`forge amend-brief`); forge.py decides what it means and prints the model for
the two steerable spawns: `forge:spec-reviewer` in the spec review (`forge review-brief`)
and `foundry:flow-mapper` on a brownfield run (`forge status`).

What the option means is tested where it is decided, in test_forge_cli.py.
Here: the prose that tells the main thread what to do with the value code
printed, and plan.md's frontmatter.
"""
from __future__ import annotations

import re
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
PLAN_MD = PLUGIN_ROOT / "commands" / "plan.md"
ACCEPTED_MODELS = ("opus", "sonnet", "haiku", "fable", "inherit")
# Where each steerable spawn is described, and the agent it spawns.
SPAWN_SITES = {"spec-reviewer": PLUGIN_ROOT / "prompts" / "spec-review.md",
               "flow-mapper": PLUGIN_ROOT / "references" / "brownfield.md"}


def test_the_accepted_values_are_the_ones_the_option_documents() -> None:
    import importlib.util
    spec = importlib.util.spec_from_file_location("forge_cli", PLUGIN_ROOT / "scripts" / "forge.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.MODELS == ACCEPTED_MODELS
    manifest = (PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    assert "opus, sonnet, haiku, fable, inherit" in manifest


def test_each_spawn_site_omits_the_parameter_when_the_option_is_unset() -> None:
    """An unset option is an empty string; passed through, it is a malformed spawn."""
    for agent, path in SPAWN_SITES.items():
        text = path.read_text(encoding="utf-8")
        assert re.search(r"pass \*{0,2}no\*{0,2} `model` parameter at all", text), f"{path.name}: the unset case for {agent}"
        assert "malformed spawn" in text, f"{path.name}: says why an empty model is not passed"


def test_each_spawn_site_records_the_spawn() -> None:
    """Forge writes no spawn log, so the line in the response is the record."""
    review = SPAWN_SITES["spec-reviewer"].read_text(encoding="utf-8")
    assert "`spawn`" in review and "Print that line" in review
    flow = SPAWN_SITES["flow-mapper"].read_text(encoding="utf-8")
    assert "spawning flow-mapper with model=<value>" in flow and "spawning flow-mapper with no model parameter (option unset)" in flow


def test_no_other_spawn_takes_the_option() -> None:
    """The researcher keeps its frontmatter pin; the cold reader and the survey agents follow the session."""
    prompts = "".join(f.read_text(encoding="utf-8") for f in (PLUGIN_ROOT / "prompts").glob("*.md"))
    assert prompts.count("forge review-brief` for the mode and the model") == 1
    assert "Pass no `model` parameter; its frontmatter decides." in prompts  # the cold reader
    assert re.search(r"^model: sonnet$", (PLUGIN_ROOT / "agents" / "researcher.md").read_text(encoding="utf-8"), re.MULTILINE)


def test_frontmatter_uses_the_current_disable_model_invocation_key() -> None:
    """AC-016: the legacy key is dead and hides nothing from the tool."""
    text = PLAN_MD.read_text(encoding="utf-8")
    assert re.search(r"^disable-model-invocation:", text, re.MULTILINE), (
        f"plan.md frontmatter does not declare `disable-model-invocation`. "
        f"That is the current key (AC-016); without it the command is not "
        f"actually hidden from the SlashCommand tool."
    )
    assert "hide-from-slash-command-tool" not in text, (
        f"plan.md still carries the legacy `hide-from-slash-command-tool` key. "
        f"It appears nowhere in current Claude Code docs and hides nothing; "
        f"AC-016 moves all nine command files to `disable-model-invocation`."
    )
