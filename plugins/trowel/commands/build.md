---
description: "Build a spec with trowel: one builder, a code check and a spec-to-code check, capped fix rounds"
argument-hint: "<spec> [--max-rounds N] [--max-agents N] [--after RUN] [--resume RUN] [--model M] [--builder-model M] [--fixer-model M] [--checker-model M] [--planner-model M]"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/trowel:*)", "Read", "Workflow"]
disable-model-invocation: "true"
---

# trowel build

```!
"${CLAUDE_PLUGIN_ROOT}/scripts/trowel" --root "${CLAUDE_PROJECT_DIR:-$PWD}" args $ARGUMENTS
```

You launch trowel's build as the `trowel:trowel-build` workflow (`${CLAUDE_PLUGIN_ROOT}/workflows/build.js`) and report
what it returns. The script holds the whole flow; you do not build, verify or run trowel commands yourself, with the
one exception in step 3.

## 1. Read the parsed arguments

The command above printed one JSON line. If `ok` is false, show `stop` and end here.

## 2. Launch

Call the **Workflow** tool with:

- `name`: `trowel:trowel-build`
- `args`: the `args` object from that line, passed as a JSON object, not a string.

Launch by `name`, never by `scriptPath`: the Workflow tool refuses a script path outside the working directory, and the
installed plugin lives in the plugin cache. The name is the plugin namespace plus the script's `meta.name`; a bare
`trowel-build` does not resolve.

Then say one line and wait; do not poll:

```
trowel is building <spec> as run <args.run> (workflow <runId>). If agents stop answering it pauses and can be continued here; from another session, /trowel:build --resume <args.run>. /trowel:model changes the models of the agents it has not started yet.
```

## 3. While it runs: the user asks about or changes the models

Each role runs on a model: `builder` and `fixer` on `opus`, `checker` (the spec-checker) and `planner` on `inherit`
(this session's model), unless the launch flags said otherwise. When the user asks which models the run is on, or
asks in any words to change them ("put the fixers on sonnet", "use haiku for the rest", "opus is out, switch"), run
this one command with the Bash tool, taking the three values from the `args` of step 1:

```
'<args.plugin_root>/scripts/trowel' --root '<args.project_root>' model --run '<args.run>' [--model M] [--builder-model M] [--fixer-model M] [--checker-model M] [--planner-model M]
```

- `M` is `opus`, `sonnet`, `haiku`, `fable` or `inherit`. `--model` is every role; a role's own flag wins over it.
  With no model flag the command only shows the models.
- It prints one JSON line. Say which roles changed (`changed`), the run's models now (`models`), and repeat
  `applies`: the change reaches every agent the run has not started yet (a slice whose dependencies are still
  building, the next spec check, the next fix round), not one already running.
- It is the only trowel command you run yourself, and it changes nothing but the models. Do not stop, restart or
  resume the workflow for it: the script picks the change up by itself. The user can also type `/trowel:model`.
- If the run has already returned `paused`, a change made this way is not seen by "continue in this session"; see
  `paused` below.

## 4. When it returns

The workflow returns `{status, message, run, run_dir, report, counts, mode, rounds, agent_calls, concerns, timeline}`,
and `died` when it is `paused`.

- `done` or `done_with_gaps`: show `message`, then read `report` and show its summary lines and every requirement that
  is not MET, with the reason the report gives, and every remaining failure. Show `concerns`. Say plainly what is not
  met first. When `message` ends with a `Next:` sentence, close with it, its commands unchanged: it is the command to
  paste into a new session (`/forge:amend <run>` when items need a decision, `/trowel:build <spec> --after <run>` otherwise).
- `capped`: the run reached its agent-call cap (`--max-agents`) and stopped early; the report covers what was done.
  Show it as for `done_with_gaps`.
- `blocked`: preflight or planning stopped the run before building. Show `message` verbatim: it names the command that
  failed and its output, or the rule a plan broke. Nothing was built. The fix is the user's to make or to ask you for:
  do not install dependencies, edit the run directory or resume on your own. Once the cause is fixed,
  `--resume <run>` runs preflight again from scratch.
- `stopped`: `init` or `resume` refused (a dirty tree, a broken seal, an existing run, the wrong branch). Show `message`.
- `paused`: agents stopped answering (a usage limit, an API outage); trowel tried each one three times. Nothing is
  lost. Show `message` and `died`, and say that the run continues in place once agents can run again. **When the user
  says to continue in this same session, do not start a new run and do not use `--resume`:** call the Workflow tool
  again with the same `name` and the same `args` as in step 2, plus `resumeFromRunId` set to the workflow run id you
  were given at launch. Every agent call that finished is answered from the run's own record at once, the first one
  that gave nothing runs again, and the run goes on from there. If that call is refused, or the session is a new one
  (the run id is gone), fall back to `/trowel:build --resume <run>`, which continues from the last completed step
  and runs again any builder or fix round an agent dropped out of. Do not continue on your own; wait for the user.
  **When the user wants to continue on another model** (the paused one hit its limit), continuing in place cannot do
  it: the agent that gave nothing runs again exactly as it was first handed over. Use
  `/trowel:build --resume <run> --model <M>` (or a role's own flag) instead, which starts the workflow afresh from the
  run's record with the new models. Tell the user that command; `message` names it too.
- `error`: show `message` and the last lines of `timeline`. A rerun with `--resume <run>` continues from the last
  completed step.

Do not retry on your own.
