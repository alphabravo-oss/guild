---
description: "Show or change the models of a trowel run, for every agent it has not started yet"
argument-hint: "[--run RUN] [--model M] [--builder-model M] [--fixer-model M] [--checker-model M] [--planner-model M]"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/trowel:*)"]
disable-model-invocation: "true"
---

# trowel model

```!
"${CLAUDE_PLUGIN_ROOT}/scripts/trowel" --root "${CLAUDE_PROJECT_DIR:-$PWD}" model $ARGUMENTS
```

The command above printed one JSON line. Report it in two or three lines and do nothing else: do not run it again,
and do not touch the run.

- `ok` false: show `stop`.
- Otherwise name the run (`run`) and its models (`models`: one per role; `inherit` is the model of the session that
  launched the run).
- When `changed` is not empty, say which roles changed, from what to what, and repeat `applies`: it says which agents
  the change reaches. When `changed` is empty and flags were given, say the run was already on those models.
