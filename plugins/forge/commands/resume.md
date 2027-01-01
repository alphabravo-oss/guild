---
description: "Resume an interrupted forge specification interview"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/forge:*)", "AskUserQuestion", "Read", "Write", "Edit", "Glob", "Grep", "Agent", "Bash(ls:*)", "Bash(cat:*)", "Bash(python3:*)", "Bash(find:*)", "Bash(wc:*)"]
disable-model-invocation: "true"
---

# Forge Resume Command

Resume an interrupted specification interview.

## STEP 1: SCAN FOR INTERRUPTED INTERVIEWS

First, scan for all existing interview state files:

```bash
ls -la forge-specs/*/state.md 2>/dev/null || echo "NO_STATE_FILES"
```

## STEP 2: HANDLE RESULTS

### If NO state files exist:

Tell the user:

> No interrupted Forge interviews found.
>
> To start a new interview, use:
> ```
> /forge:plan "your feature name"
> ```

Then STOP — do not continue.

### If state files exist:

For each `forge-specs/*/state.md` found, run forge's status command on its directory. It works the phase out from the files the session holds (the `phase:` line in the state file is only a copy of this) and prints one JSON line with `phase`, `model`, `questions`, and `max_questions` when a limit was set:

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root "${CLAUDE_PROJECT_DIR:-$PWD}" status --dir forge-specs/<slug>
```

Read `feature_name` and `started_at` from the state file's frontmatter. Then present the list to the user using AskUserQuestion with options like:
- Option 1: "Feature Name A (started: 2026-01-15, phase: R2_INTERVIEW)"
- Option 2: "Feature Name B (started: 2026-01-17, phase: R0_SURVEY)"

## STEP 3: RESUME SELECTED INTERVIEW

Once the user selects an interview:

1. Read the full state file (it includes the opening prompt, the run plan under `run_plan:` when one was written, and the session's paths).
2. Read `transcript.md` in full and run `forge ledger`: together they are everything the interview has settled so far. A `draft.md` left by an older forge can be ignored.
3. Resume from the phase `forge status` printed. `forge <command>` below is the command above with another subcommand.

### R0_SURVEY
- No survey file and no answer exists yet. If the state file has no `run_plan:`, read `${CLAUDE_PLUGIN_ROOT}/commands/plan.md` (do not run the `forge init` it names) and do its RUN PLAN first look.
- Then run the steps the plan switched on: the survey, or, when the plan or `--no-survey` skips it, straight to `phases/research.md`.

### R1_SYNTHESIZE
- Some survey files exist and `reality.md` does not. Check them against the run plan, spawn again any agent whose file is missing, then write the reality document.

### R1_5_RESEARCH
- `reality.md` exists and nothing has been asked. Read `phases/research.md`. If `reality.md` has no `## Research Findings` section, do R1.5 as the run plan says; then R1.75.

### R2_INTERVIEW
- Read the reality document (if a survey ran) and `phases/interview.md`.
- If no transcript entry is tagged `[IMPLICIT_FACT:...]` yet, finish R1.75 (`phases/research.md`) first.
- Continue the interview from the last answer in the transcript: sort what is still open into the two piles of rule 4. Do not ask again what the ledger shows as settled.
- Tell the user: "Resuming interview for: [FEATURE_NAME], after [last A-NNN]."

### R3_SPEC or R4_VALIDATE
- A spec has been written. Read `phases/spec.md` and take up its FINALIZATION SEQUENCE where the files show it stopped: no `cold-read.json` means the cold read (step 5) is next; no passed review means step 6; `R4_VALIDATE` means the review passed and the gate (step 7) is next. If the user had more to add, return to R2 first.

## RULES AND FINALIZATION (the same as /forge:plan)

A resumed interview follows the same rules as a fresh one. They are on disk in the session directory:

1. **The prompt stored in the state file**, and the phase files it names (`phases/research.md`, `phases/interview.md`, `phases/spec.md` beside the state file): every phase from R1.5 on, the interview rules, the spec template and its verbatim-fidelity rules, and the **FINALIZATION SEQUENCE**, which is the only copy of the steps. Read the file for the phase you are resuming before you continue.
2. **A session started by an older forge** may have a `phases/spec.md` with no FINALIZATION SEQUENCE heading, or no phase files at all. Then read `${CLAUDE_PLUGIN_ROOT}/prompts/finalization.md` for the sequence (where it says `{{PLUGIN_ROOT}}`, that is `${CLAUDE_PLUGIN_ROOT}`), and where the session's own text says to write the appendix by hand, run `forge appendix` in its place.
3. **The run plan and the survey rules** are in `${CLAUDE_PLUGIN_ROOT}/commands/plan.md`. Read it only for a run stopped before R2.

The model for the spec-reviewer spawn is whatever `forge review-brief` prints as `model`: the option as it was when the session started.

When the user says "done", "finalize", "finished", or similar, follow that FINALIZATION SEQUENCE in full, from the spec body to `<promise>SPEC FORGED</promise>`. A resumed spec passes the same gates as any other; none is skipped because the interview was interrupted.

If the state file says `mode: brownfield`, also read `${CLAUDE_PLUGIN_ROOT}/references/brownfield.md` in full before continuing: it replaces R0 and R2 for that run.

`forge <command>` in the session's instructions is `"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root <project root> <command> --dir <the session directory>`; use this path, not the one the state file recorded, which may be an older install; the same goes for the plugin path written inside the phase files. Answers are recorded with `forge answer` only. A session started before 4.16 has no `decisions.md`: the command starts one, and it holds only what is settled from here on.

Paths come from the state file's frontmatter (`spec_path`, `json_path`, `progress_path`, `transcript_path`), not from this text.

The spec is the deliverable. A builder builds it.
