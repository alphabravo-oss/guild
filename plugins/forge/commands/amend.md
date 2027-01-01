---
description: "After a build: decide what it left open, update the spec, and get the command for the next build"
argument-hint: "[TROWEL_RUN]"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/forge:*)", "Bash(python3:*)", "Bash(git:*)", "Bash(find:*)", "Bash(wc:*)", "AskUserQuestion", "Read", "Write", "Edit", "Glob", "Grep", "Agent"]
disable-model-invocation: "true"
---

# Forge amend command

A build has finished and its report lists requirements not met and items "for your call". Some of that is work another build finishes. The rest is a decision nobody made: the spec and the code disagree, a requirement needs a person, a requirement cannot be checked. This command puts those decisions to the user, writes the answers into the spec, and hands back the command for the next build. From start to end it keeps to the limit the finalization sequence sets, spec documents only: the code is the next build's work.

Argument: `$ARGUMENTS` is a trowel run name, or empty for the latest finished run of a forge spec.

## Step 1: read the build

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root "${CLAUDE_PROJECT_DIR:-$PWD}" amend-brief --model-option '${user_config.model}' --run <RUN, only if one was given>
```

Run it exactly as written apart from `--run`: `--model-option` hands code forge's `model` option, which it checks and keeps for the reviewer spawn when the spec is amended. It writes the brief to `amend-brief.json` beside the spec and prints one JSON line: `summary`, the brief's path as `brief`, and the session directory as `dir`. Show the user the summary. Every other `forge <command>` below is `"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root <project root> <command> --dir <dir>`, and prints one JSON line with `ok` in it. If it says there is nothing to amend, stop.

Read the brief in full, then `transcript.md` and the spec body (not the appendix, which repeats the transcript). Read `phases/interview.md` in the session directory too: the two interview rules named below are in it, and applying them from memory misses what they ask for. Open the run's `report.md` only for an item the brief cut short.

If the brief says the spec has changed since the build read it, say so and ask whether to go on: the report may describe requirements that no longer read the same.

## Step 2: sort what is left

Every item in `needs_call`, every requirement in `not_met`, and every entry in `failing_checks` goes into exactly one of these. Before you sort an item that turns on what the code does, open the file at the line given and check the claim: a fixer's and a checker's notes are both written with confidence, and one of them is wrong in every dispute.

| It is | When | What happens |
|---|---|---|
| **Unfinished work** | A requirement not met whose gaps nobody disputed or reported blocked; nothing about the spec is in question. | No question, because there is nothing to decide. The next build finishes it. List it. |
| **A dispute** | A fixer reported `disputed`: it holds that the code is right and the gap is wrong. | An individual question. Show the requirement's words, what the checker found, what the fixer answered, and what you saw in the code. Options: the requirement stands as written (the next build must meet it); the requirement changes to what the code does (ask for the wording, or offer it); the requirement is dropped. |
| **Needs a person** | A fixer reported `blocked` because the step needs someone or something outside the repository (an administrator, a credential, a deploy), or the requirement is about how the work is delivered (commit order, commit messages, a pull request). | An individual question. Options: make it a manual step (it moves to `## Manual Steps` as `MS-NNN`); rewrite it as something a build can check (ask what); drop it. |
| **Blocked by trowel's own rules** | A fixer reported `blocked` on a file it may not commit, a test it may not change, or a check it cannot run. | Say what stopped it. Ask only if the spec caused it (a test the spec makes obsolete: should the spec say so?). Otherwise it is for the user to do by hand; list it with what to do. |
| **Cannot be checked** | A requirement the checker could not judge, or judged differently each round, because the spec gives no way to tell. | An individual question: what observation or command settles it. |
| **A failing check** | An entry in `failing_checks` that no gap explains. | No spec question unless the spec named the wrong command or directory; then fix the spec's wording and say so. Otherwise list it: the user fixes or accepts it before the next build. |

Follow the "ask only what only the user can answer" rule of the interview for what becomes an individual question and what goes into a block of defaults.

Show the user the sorted list before the first question: how many decisions there are, and what needs none. It tells them how much is being asked of them.

## Step 3: ask, and record

Ask each question with AskUserQuestion, and record it with `forge answer` as the "verbatim transcript" rule describes; the command continues the transcript's numbering. Give the first one `"preface": "Amendment after trowel run <run> (<met> met, <not met> not met)."`, a line the transcript carries forever. Earlier entries stay as they are, because the spec cites them; an answer that changes one is recorded as a replacement.

## Step 4: amend the spec

Change only what an answer changed, since the rest has been reviewed. For each decision:

- **Requirement changes:** rewrite it in place, keeping its ID, quoting the new answer with `[from A-NNN]`. A Locked requirement stays Locked only if the new answer states the decision.
- **Requirement dropped:** remove it, and remove or reword every acceptance criterion, observable truth and table row that rested on it. Retire its ID with it, because the earlier build's report still uses that ID for the old requirement.
- **Manual step:** move it to `## Manual Steps` as the next `MS-NNN`, citing the new answer; add the section if the spec has none.
- **Requirement stands:** leave it alone. If the dispute showed why a builder misread it, add the one clarifying sentence the user gave, cited.

Then follow the finalization sequence in `phases/spec.md` in the session directory, which also holds the spec's rules and the spec review and validation phases. Start at the "forge appendix" step, so that the appendix holds the whole new transcript. Skip the "cold read" step unless an answer added a requirement, because each pass costs the user another round of questions. Go through the "spec review" step and the "gate in code" step, and carry on in that file's own order up to the "delete the state file" step. There "Hand over the next build" below takes over.

If no answer changed the spec, skip this and say so.

## Step 5: hand over the next build

```bash
forge handoff --continue-from <run>
```

The trowel command in its `text` carries `--after <run>`: the new build measures from the earlier run's starting commit, so what that run left failing is still reported. Run `forge report` and show its `summary` in one line. Then show `text` unchanged, then, under it, in this order and nothing else:

1. **Decided:** one line per answer, with the requirement it changed.
2. **Left for the next build:** the unfinished work.
3. **Left for you:** failing checks and anything blocked by trowel's rules, each with what to do.

If nothing is left for a build (every unmet requirement was dropped, moved to a manual step, or changed to what the code already does), say that no further build is needed and that a new build would only confirm it.

Then output `<promise>SPEC AMENDED</promise>` and stop, as the finalization sequence does after its own promise.

## A session from an older forge

The first line of each phase file names the forge version that wrote it: `<!-- forge X.Y.Z -->`. A session whose phase files have no version line was started by 4.17.0 or older. Follow its phase files as they stand, since they belong together; find a step or rule named above by searching for its words in upper or lower case, and read the dotted labels in them as:

| Label | Phase |
|---|---|
| `R0` | survey |
| `R1` | synthesis |
| `R1.5` | research |
| `R1.75` | implicit facts |
| `R2` | interview |
| `R3` | spec |
| `R3.4` | cold read |
| `R3.5` | spec review |
| `R4` | validation |

Three things can be missing from a session older still:

- **The finalization sequence, or a phase file.** When `phases/spec.md` has no finalization sequence heading, in upper or lower case, read `${CLAUDE_PLUGIN_ROOT}/prompts/finalization.md`, and `spec-review.md` and `validate.md` beside it. When there is no `phases/interview.md`, read `interview.md` there.
- **The model for the spec reviewer.** When the spec review in `phases/spec.md` does not say where it comes from, `${CLAUDE_PLUGIN_ROOT}/prompts/spec-review.md` does.
- **The ledger.** A session directory from before 4.16 has no `decisions.md`; `forge answer` starts one.
