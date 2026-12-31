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

For each `forge-specs/*/state.md` file found (exclude `forge-draft.md`), read the YAML frontmatter to extract:
- `feature_name` — The human-readable feature name
- `started_at` — When the interview was started
- `phase` — Which phase was in progress (R0_SURVEY, R1_SYNTHESIZE, R2_INTERVIEW, R3_SPEC, R4_VALIDATE)

Then present the list to the user using AskUserQuestion with options like:
- Option 1: "Feature Name A (started: 2026-01-15, phase: R2_INTERVIEW)"
- Option 2: "Feature Name B (started: 2026-01-17, phase: R0_SURVEY)"

## STEP 3: RESUME SELECTED INTERVIEW

Once the user selects an interview:

1. Read the full state file content (includes the complete prompt)
2. Read the draft spec file at `forge-specs/*/draft.md` if it exists
3. Check the `phase` field to determine where to resume:

### Resume from R0_SURVEY:
- Check which survey files already exist in the survey directory
- Re-spawn any missing survey agents
- Then continue to R1 → R2 → R3 → R4

### Resume from R1_SYNTHESIZE:
- Read existing survey files
- Write the reality document
- Continue to R2 → R3 → R4

### Resume from R2_INTERVIEW:
- Read the reality document (if survey was performed)
- Read the draft spec to understand what's been gathered
- Continue the interview from where it left off
- Tell the user: "Resuming interview for: [FEATURE_NAME]. I'll review the draft and continue."

### Resume from R3_SPEC or R4_VALIDATE:
- Read all gathered information
- Generate/complete the spec

## RULES AND FINALIZATION (the same as /forge:plan)

A resumed interview follows the same rules as a fresh one, and they live in two places:

1. **The prompt stored in the state file** you just read, and the phase files it names (`phases/research.md`, `phases/interview.md`, `phases/spec.md` beside the state file): every phase, the interview rules, the spec template and its verbatim-fidelity rules. Read the file for the phase you are resuming before you continue. A session started by an older forge has no phase files; its state file holds everything.
2. **The text of the `/forge:plan` command.** Read `${CLAUDE_PLUGIN_ROOT}/commands/plan.md` in full now. Do not run the `forge init` command it names: the session already exists. From it you need the run plan (for a run stopped before R2), the survey rules, and the **FINALIZATION SEQUENCE**, which is the only copy of the steps.

When the user says "done", "finalize", "finished", or similar, follow that FINALIZATION SEQUENCE in full: the transcript appendix, the cold read (step 4.2), the spec review (step 4.5), the validator gate (step 5), the JSON spec, the progress file, the build handoff (step 9.5), then `<promise>SPEC FORGED</promise>`. A resumed spec passes the same gates as any other; none is skipped because the interview was interrupted.

One difference: forge's `model` option is substituted only when `/forge:plan` itself runs. Read from a file, the two model lines in `plan.md` show an unsubstituted placeholder, which its own rules treat as "option unset": spawn the spec reviewer (and the flow-mapper, in a brownfield run) with no `model` parameter.

If the state file says `mode: brownfield`, also read `${CLAUDE_PLUGIN_ROOT}/references/brownfield.md` in full before continuing: it replaces R0 and R2 for that run.

`forge <command>` in the session's instructions is `"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root <project root> <command> --dir <the session directory>`; use this path, not the one the state file recorded, which may be an older install. Answers are recorded with `forge answer` only. A session started before 4.16 has no `decisions.md`: the command starts one, and it holds only what is settled from here on.

Paths come from the state file's frontmatter (`spec_path`, `json_path`, `progress_path`, `transcript_path`), not from this text.

The spec is the deliverable. A builder builds it.
