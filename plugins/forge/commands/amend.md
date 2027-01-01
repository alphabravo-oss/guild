---
description: "After a build: decide what it left open, update the spec, and get the command for the next build"
argument-hint: "[TROWEL_RUN]"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/forge:*)", "Bash(python3:*)", "Bash(git:*)", "Bash(find:*)", "Bash(wc:*)", "AskUserQuestion", "Read", "Write", "Edit", "Glob", "Grep", "Agent"]
disable-model-invocation: "true"
---

# Forge Amend Command

A build has finished and its report lists requirements not met and items "for your call". Some of that is work another build finishes. The rest is a decision nobody made: the spec and the code disagree, a requirement needs a person, a requirement cannot be checked. This command puts those decisions to the user, writes the answers into the spec, and hands back the command for the next build. It changes spec documents only, never the project's code.

Argument: `$ARGUMENTS` is a trowel run name, or empty for the latest finished run of a forge spec.

## STEP 1: READ THE BUILD

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root "${CLAUDE_PROJECT_DIR:-$PWD}" amend-brief --model-option '${user_config.model}' --run <RUN, only if one was given>
```

Run it exactly as written apart from `--run`: `--model-option` hands code forge's `model` option, which it checks and keeps for the reviewer spawn in step 4. It writes the brief to `amend-brief.json` beside the spec and prints one JSON line: `summary`, the brief's path as `brief`, and the session directory as `dir`. Show the user the summary. Every other `forge <command>` below is `"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root <project root> <command> --dir <dir>`, and prints one JSON line with `ok` in it. If it says there is nothing to amend, stop.

Read the brief in full, then `transcript.md` and the spec body (not the appendix). Open the run's `report.md` only for an item the brief cut short.

If the brief says the spec has changed since the build read it, say so and ask whether to go on: the report may describe requirements that no longer read the same.

## STEP 2: SORT WHAT IS LEFT

Every item in `needs_call`, every requirement in `not_met`, and every entry in `failing_checks` goes into exactly one of these. Before you sort an item that turns on what the code does, open the file at the line given and check the claim: a fixer's and a checker's notes are both written with confidence, and one of them is wrong in every dispute.

| It is | When | What happens |
|---|---|---|
| **Unfinished work** | A requirement not met whose gaps nobody disputed or reported blocked; nothing about the spec is in question. | No question. The next build finishes it. List it. |
| **A dispute** | A fixer reported `disputed`: it holds that the code is right and the gap is wrong. | An individual question. Show the requirement's words, what the checker found, what the fixer answered, and what you saw in the code. Options: the requirement stands as written (the next build must meet it); the requirement changes to what the code does (ask for the wording, or offer it); the requirement is dropped. |
| **Needs a person** | A fixer reported `blocked` because the step needs someone or something outside the repository (an administrator, a credential, a deploy), or the requirement is about how the work is delivered (commit order, commit messages, a pull request). | An individual question. Options: make it a manual step (it moves to `## Manual Steps` as `MS-NNN`); rewrite it as something a build can check (ask what); drop it. |
| **Blocked by trowel's own rules** | A fixer reported `blocked` on a file it may not commit, a test it may not change, or a check it cannot run. | Say what stopped it. Ask only if the spec caused it (a test the spec makes obsolete: should the spec say so?). Otherwise it is for the user to do by hand; list it with what to do. |
| **Cannot be checked** | A requirement the checker could not judge, or judged differently each round, because the spec gives no way to tell. | An individual question: what observation or command settles it. |
| **A failing check** | An entry in `failing_checks` that no gap explains. | No spec question unless the spec named the wrong command or directory; then fix the spec's wording and say so. Otherwise list it: the user fixes or accepts it before the next build. |

Follow interview rule 4 from `/forge:plan`: an individual question only where the options differ in what the user gets; decisions with one sensible answer go in a single block of defaults the user can accept or correct. Do not ask about unfinished work.

Show the user the sorted list before the first question: how many decisions there are, and what needs none.

## STEP 3: ASK, AND RECORD

Ask each question with AskUserQuestion. After each answer, record the question and the answer at once with `forge answer` (write `answer.json` in the session directory as interview rule 8 of `/forge:plan` describes; the command continues the transcript's numbering). Give the first one `"preface": "Amendment after trowel run <run> (<met> met, <not met> not met)."`, a line the transcript carries forever. Never edit an earlier entry, and never write `transcript.md` yourself. A session directory from before 4.16 has no `decisions.md`; the command starts one.

## STEP 4: AMEND THE SPEC

Change only what an answer changed. For each decision:

- **Requirement changes:** rewrite it in place, keeping its ID, quoting the new answer with `[from A-NNN]`. A Locked requirement stays Locked only if the new answer states the decision.
- **Requirement dropped:** remove it, and remove or reword every acceptance criterion, observable truth and table row that rested on it. Do not reuse its ID.
- **Manual step:** move it to `## Manual Steps` as the next `MS-NNN`, citing the new answer; add the section (with its template line) if the spec has none.
- **Requirement stands:** leave it alone. If the dispute showed why a builder misread it, add the one clarifying sentence the user gave, cited.

Then follow the FINALIZATION SEQUENCE from step 4. It is in `phases/spec.md` in the session directory, with the spec's rules and the review and validation phases it refers to; for a session whose `phases/spec.md` has no such heading (an older forge wrote it), read `${CLAUDE_PLUGIN_ROOT}/prompts/finalization.md`, `spec-review.md` and `validate.md`. From step 4: run `forge appendix` so the appendix holds the whole new transcript (do not edit the appendix yourself), run the spec review (step 6: `forge review-brief`, which also prints the `model` for the spawn, then the reviewer, then `forge review`) and the validator gate (step 7: `forge validate --seal`), and update the JSON spec. Skip the cold read (step 5) unless an answer added a requirement.

If no answer changed the spec, skip this step and say so.

## STEP 5: HAND OVER THE NEXT BUILD

```bash
forge handoff --continue-from <run>
```

The trowel command in its `text` carries `--after <run>`: the new build measures from the earlier run's starting commit, so what that run left failing is still reported. Run `forge report` and show its `summary` in one line. Then show `text` unchanged, then, under it, in this order and nothing else:

1. **Decided:** one line per answer, with the requirement it changed.
2. **Left for the next build:** the unfinished work from step 2.
3. **Left for you:** failing checks and anything blocked by trowel's rules, each with what to do.

If nothing is left for a build (every unmet requirement was dropped, moved to a manual step, or changed to what the code already does), say that no further build is needed and that a new build would only confirm it.

Then output `<promise>SPEC AMENDED</promise>` and stop. Do not start a build, change code, or offer to.
