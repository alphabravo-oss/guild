---
description: "Explain how trowel builds a spec and what its flags do"
hide-from-slash-command-tool: "true"
---

# trowel help

Explain the following to the user, compactly and in your own words.

## What trowel is

A small spec-to-code build workflow: `/trowel:build <spec>`. It aims for about an hour per feature and old foundry's
level of correctness, with a handful of agent calls. It is one Workflow script plus small Python helpers, with three
agents and no MCP server.

## The flow

1. **Preflight**, in code: the spec's seal if it carries one, a clean working tree, the project's build, lint and test commands, the
   spec's integration or end-to-end check, and proof it can start here (its runner, a Docker daemon if it uses one, a
   dry start, the build at the base commit). If code cannot name the check, one cheap agent does. Where `node_modules`
   is missing next to a `package.json` and its lockfile, preflight runs the lockfile install first. A check that cannot
   start stops the run with the failing command and its output; fix the cause and `--resume` runs it again.
2. **Plan**, in code first: if the spec fits one builder's budget, one builder. Only an over-budget spec gets a
   planner, which splits it by ten written rules (S1-S10), checked in code.
3. **Build**: one builder per slice, on Opus unless you choose another model (one for most specs), test-first, from the spec text verbatim. It must run the
   integration check and read its result before it reports.
4. **Verify**, side by side: code runs build, lint, the full unit suite and the integration check against the base
   commit; one spec-checker (old foundry's PROVE method) reads the spec, then the code, and reports every gap.
5. **Fix**: one fixer per slice gets every failure and gap at once; a behavioural fix needs a test that fails before
   and passes after. Code re-checks everything; the spec-checker re-checks only the gaps it reported. At most
   `--max-rounds` rounds. An item a fixer reports as blocked or disputed, with its reason, gets one more look in the
   next round; if it still stands it is parked for you, and no further round is spent on it.
6. **Report**: `trowel-archive/<run>/report.md`, a verdict per requirement with evidence, what remains, timings and
   the number of agent calls. A `## Manual Steps` section in the spec is carried into the report, not built or judged.

## Flags

- `--max-rounds N`: fix rounds before what remains goes to the report (default 2; 0 reports without fixing).
- `--max-agents N`: a hard cap on agent calls for the run (default 60); the report still runs when it is reached.
- `--after RUN`: a new build on top of a finished run's code (after the spec changed, or for more fix rounds). It keeps that
  run's base commit, so a check the earlier run left failing still counts as a failure. Be on the branch that has its work.
- `--model M`: the model of every builder, fixer, spec-checker and planner; `--builder-model`, `--fixer-model`,
  `--checker-model` and `--planner-model M` set one role and win over `--model`. M is `opus`, `sonnet`, `haiku`, `fable`
  or `inherit` (the model of the session that launched the run). Unset, builders and fixers run on Opus and the others
  on the session's model. They work on `--resume` too.
- `/trowel:model [--run RUN] [the same flags]`: with no flag, shows a run's models; with one, changes them while the
  run is going, for every agent it has not started yet: a slice whose dependencies are still building, the next spec
  check, the next fix round. An agent already running keeps its model. Without `--run` it is the latest run.
- A run pauses when agents stop answering (a usage limit, an API outage), after trying each one three times. In the same
  session, saying "continue" resumes that same workflow run: finished agent calls are not repeated. To continue on
  another model instead, use `--resume RUN --model M`.
- `--resume RUN`: continue a stopped run from its last completed step (on its `trowel/<run>` branch).

The reasons for each step are in the plugin's README.
