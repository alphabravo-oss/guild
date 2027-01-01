---
description: "Resume an interrupted forge specification interview"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/forge:*)", "AskUserQuestion", "Read", "Write", "Edit", "Glob", "Grep", "Agent", "Bash(ls:*)", "Bash(cat:*)", "Bash(python3:*)", "Bash(find:*)", "Bash(wc:*)"]
disable-model-invocation: "true"
---

# Forge resume command

Resume an interrupted specification interview.

## Step 1: scan for interrupted interviews

Scan for all existing interview state files:

```bash
ls -la forge-specs/*/state.md 2>/dev/null || echo "NO_STATE_FILES"
```

## Step 2: handle the results

### If no state files exist

Tell the user:

> No interrupted Forge interviews found.
>
> To start a new interview, use:
> ```
> /forge:plan "your feature name"
> ```

Then stop, since there is nothing to resume.

### If state files exist

For each `forge-specs/*/state.md` found, run forge's status command on its directory. It works the phase out from the files the session holds (the `phase:` line in the state file is only a copy of this) and prints one JSON line with `phase`, `model`, `questions`, and `max_questions` when a limit was set:

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root "${CLAUDE_PROJECT_DIR:-$PWD}" status --dir forge-specs/<slug>
```

Read `feature_name` and `started_at` from the state file's frontmatter. Then present the list to the user using AskUserQuestion with options like:
- Option 1: "Feature Name A (started: 2026-01-15, phase: interview)"
- Option 2: "Feature Name B (started: 2026-01-17, phase: survey)"

## Step 3: resume the selected interview

Once the user selects an interview:

1. Read the full state file (it includes the opening prompt, the run plan under `run_plan:` when one was written, and the session's paths).
2. Read `transcript.md` in full and run `forge ledger`: together they are everything the interview has settled so far. A `draft.md` left by an older forge can be ignored, because nothing reads it any more.
3. Resume from the phase `forge status` printed, as the section for it below says. `forge <command>` below is the command above with another subcommand.

### `R0_SURVEY`: survey

- No survey file and no answer exists yet. If the state file has no `run_plan:`, read `${CLAUDE_PLUGIN_ROOT}/commands/plan.md` and do the first look of its "Run plan" section. Leave out the `forge init` that file opens with, because this session already exists.
- Then run the steps the plan switched on: the survey, or, when the plan or `--no-survey` skips it, straight to `phases/research.md`.

### `R1_SYNTHESIZE`: synthesis

- Some survey files exist and `reality.md` does not. Check them against the run plan, spawn again any agent whose file is missing, then write the reality document.

### `R1_5_RESEARCH`: research

- `reality.md` exists and nothing has been asked. Read `phases/research.md`. If `reality.md` has no `## Research Findings` section, do the research phase as the run plan says; then the implicit facts phase.

### `R2_INTERVIEW`: interview

- Read the reality document (if a survey ran) and `phases/interview.md`.
- If no transcript entry is tagged `[IMPLICIT_FACT:...]` yet, finish the implicit facts phase (`phases/research.md`) first, because the validator refuses a transcript without one.
- Continue the interview from the last answer in the transcript: sort what is still open into the two piles of the "ask only what only the user can answer" rule. What the ledger shows as settled is settled; asking it again spends the user's attention on an answer forge has.
- Tell the user: "Resuming interview for: [FEATURE_NAME], after [last A-NNN]."

### `R3_SPEC` or `R4_VALIDATE`: spec, cold read, spec review or validation

- A spec has been written. Read `phases/spec.md` and take up its finalization sequence where the files show it stopped. With no `cold-read.json`, the "cold read" step is next. With a cold read and no passed review, the "spec review" step is next. `R4_VALIDATE` means the review passed and the "gate in code" step is next. If the user had more to add, return to the interview first.

## Rules and finalization

A resumed interview follows the same rules as a fresh one. They are on disk in the session directory:

1. **The prompt stored in the state file** names the phase files beside it (`phases/research.md`, `phases/interview.md`, `phases/spec.md`) and says when to read each. Start with the file for the phase you are resuming.
2. **The run plan and the survey rules** are in `${CLAUDE_PLUGIN_ROOT}/commands/plan.md`. Read it in full only for a run stopped before the interview. From the interview on, the phase files hold the instructions; where one of them names a section of the command, that section is in `plan.md`.

When the user gives the word to finalize, follow the finalization sequence in `phases/spec.md` in full: from its first steps and the "write the spec body" step, through the "delete the state file" step, to `<promise>SPEC FORGED</promise>`. A resumed spec passes the same gates as any other, because an interruption says nothing about whether the spec is right.

If the state file says `mode: brownfield`, also read `${CLAUDE_PLUGIN_ROOT}/references/brownfield.md` in full before continuing: it replaces the survey and the interview for that run.

`forge <command>` in the session's instructions is `"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root <project root> <command> --dir <the session directory>`. Use this path and not the one the state file recorded, which may be an older install; the same goes for the plugin path written inside the phase files.

Paths to the session's files come from the state file's frontmatter (`spec_path`, `transcript_path` and the others there), because `--output-dir` can put them somewhere else.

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

- **The finalization sequence.** When `phases/spec.md` has no such heading, in upper or lower case, or there are no phase files at all, read `${CLAUDE_PLUGIN_ROOT}/prompts/finalization.md` for the sequence (where it says `{{PLUGIN_ROOT}}`, that is `${CLAUDE_PLUGIN_ROOT}`). Where the session's own text says to write the appendix by hand, run `forge appendix` in its place.
- **The model for the spec reviewer.** When the spec review in `phases/spec.md` does not say where it comes from, `${CLAUDE_PLUGIN_ROOT}/prompts/spec-review.md` does.
- **The ledger.** A session started before 4.16 has no `decisions.md`: `forge answer` starts one, and it holds only what is settled from here on.
