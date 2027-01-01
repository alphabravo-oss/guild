---
description: "Start a codebase-aware specification interview for a feature"
argument-hint: "FEATURE_NAME [--context FILE] [--output-dir DIR] [--no-survey] [--focus DIRS] [--first-principles] [--standard] [--brownfield] [--greenfield] [--cosmetic]"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/forge:*)", "Bash(python3:*)", "Bash(find:*)", "Bash(wc:*)", "AskUserQuestion", "Read", "Write", "Edit", "Glob", "Grep", "Agent"]
disable-model-invocation: "true"
---

# Forge plan command

```!
"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root "${CLAUDE_PROJECT_DIR:-$PWD}" init --model-option '${user_config.model}' $ARGUMENTS
```

The command above printed one JSON line. If `ok` is false, show `stop` and end here, because no session was started. Otherwise Read the file it names as `read` in full, now: it is the session prompt for this session, and `dir` is the session directory.

The line's `model_option` says how forge's `model` option arrived (`unset`, `not substituted`, or the value), and code keeps it for the session. `forge review-brief` and `forge status` print the model for the two spawns that take it, the spec reviewer and, on a brownfield run, the flow-mapper, so take it from there and not from the option.

This command runs a codebase-aware specification interview. Follow the session prompt exactly, because it holds what this text does not: this session's paths, its flags and the instructions of each phase.

**forge's code steps.** `forge <command>` below means the Forge command line given in the session prompt under "Session information". When the line a command prints has `ok` false, read `error` and fix what it names. These commands do the parts of a run that must come out the same every time: record an answer (`answer`), read the decision ledger (`ledger`), tell the session's phase and spawn model (`status`), size the spec (`size`), attach the transcript appendix (`appendix`), check a review (`review-brief`, `review`), run the gate (`validate`), write the handoff (`handoff`) and write the run's report (`report`). Use them and leave the scripts behind them alone: the commands also record what happened, and the phase, the review rounds and the report are worked out from that record. The files they write (`transcript.md`, `decisions.md`, the spec's appendix) are theirs to write, as the interview rule "Verbatim transcript" and the finalization sequence say.

## Run plan

Before the survey, decide which steps this run needs. There is no single mode to pick. Each step below is switched on or off by what a first look at the request and the code shows, and the result is the **run plan**. The session prompt's phases take from it whether they run, how many agents they use, and what they cover.

**Why steps and not modes.** What a run needs depends on what the request touches, not on the size of the repository: a new service inside a large monorepo is still new, a small repository with real code still needs its request trace, and a one-line copy change needs neither a full survey nor research.

### First look (you do this yourself, with Grep, Glob and Read; no agents)

Keep it to a few minutes, because its only job is to make the five decisions below.

1. **The request.** The feature name, the `--prompt` text and the `--context` file together.
2. **Pre-divided work.** Make the check in the section "Pre-divided work" below. It comes this early because its answer can change how many specs this run writes.
3. **The target.** The directories this request will touch. Take them from `--focus` when given, then from paths the request names, then by searching the code for the names the request uses (routes, commands, components, tables, config keys, error text) and taking the directories with hits. Note every name that has no hit: those are things the request adds. Count the source files with the command below, in the target directories only, because the survey covers those and not the whole repository.
   ```bash
   find <target dirs> -type f \( -name "*.go" -o -name "*.ts" -o -name "*.tsx" -o -name "*.js" -o -name "*.jsx" -o -name "*.py" -o -name "*.rs" \) \
     -not -path "*/vendor/*" -not -path "*/node_modules/*" -not -path "*/target/*" -not -path "*/__pycache__/*" \
     -not -name "*_test.go" -not -name "*.test.ts" -not -name "*.test.tsx" -not -name "*.spec.ts" \
     | wc -l
   ```
4. **The spec type**, from the request, using the table in the section "Spec type detection" below. It is decided here, before the survey, because it changes what the survey looks for. Write it to `state.md` as `spec_type:`.
5. **Dependencies.** Whether the request names a library, service, protocol or external API, and whether the project's manifests (go.mod, package.json, pyproject.toml, Cargo.toml or equivalent) already declare it.

### The five decisions

| Step | Run it when | Otherwise |
|---|---|---|
| **Survey** | The target holds code. Scope every survey agent to the target directories, not the repository, because a map of unrelated packages is of no use to the specification. More than 20 source files in the target: four survey agents, one per area. 20 or fewer: one survey agent that writes all four survey files. | The target is a new directory in an existing repository: one survey agent reads the nearest sibling (the closest existing service, package or page of the same kind) for the conventions the new code must follow, and writes `survey/architecture.md` only. The repository is empty: skip the survey, as `--no-survey` does. |
| **Request trace** (part of the survey) | At least one name from the request has a hit in the code, so the request changes or builds on something that exists. The section "Survey rules" below says how it is done. | Nothing the request names exists yet, or the change is text only (copy, docs, a styling value, a version bump with no API change). |
| **Research** | The request adds a dependency the manifests do not declare, upgrades one, or relies on an external API, a protocol, or library behaviour that differs between versions. Research those claims and nothing else, because the others are settled by the code. | Skip it, as the research phase describes. |
| **Interview depth** | The interview always runs. Start with the request-vs-code mismatches and the decisions the request leaves open, in that order. | When the first look and the survey leave three or fewer open decisions (typical of a text-only change or a narrow bug fix), ask those, confirm scope and acceptance in one question, and offer to finalize. Leave the general question progression out, because its rounds would only add questions this change does not need. |
| **Flow delta** | The user passed `--brownfield` or asks for it. Then follow the section "Brownfield" at the end of this file. | The first look leaves it off. Suggest it only when both hold: the user has said the spec will be built with Foundry, and the request is one flow with one place it attaches to the existing code. |

The implicit facts phase, the spec, the cold read, the spec review and the validation always run. The implicit facts phase asks only about the environment facts that bear on the request, so on a text-only change it may ask nothing.

**The spec type shapes the survey.** Add one of these lines to each survey prompt:

- `BUG_FIX`: "Find where the reported behaviour happens. Report what the code does on that path today, with file:line, and which existing test covers the path or should have."
- `MIGRATION`: "List every source artifact that must be ported (grep for them; give the command you used), as the candidate source inventory."
- `REFACTOR`: "For every symbol to be moved or reshaped, list its callers and its tests, and the public surface that must not change."
- `GREENFIELD`: "Report where the new work attaches to existing code, and the nearest existing code of the same kind to mirror."

**Why the flow delta is opt-in.** Only Foundry reads `flow-delta.json`; trowel and any other builder read `spec.md` alone. Its interview assumes one entrypoint and one chain of hops, which does not describe work made of several independent changes. What it finds that a plain interview would miss, places where the request assumes something the code does not do, the request trace finds too.

### Flags fix steps; the first look decides the rest

| Flag | Fixes |
|---|---|
| `--standard` | Survey and request trace on. |
| `--greenfield` | Request trace off. The survey reads only for conventions. |
| `--cosmetic` | Request trace off, research off, short interview. |
| `--brownfield` | Flow delta on. |
| `--no-survey` | Survey, request trace and research off. |

When a flag contradicts the first look (`--cosmetic` on a request that changes behaviour, `--greenfield` on a request that names code which exists), keep the flag, because the user chose it, and ask the question below.

### Show the plan, and ask only when it matters

Write the run plan to `run-plan.md` in the survey directory and to `state.md` under `run_plan:`, so that a resumed session has it. Print it in your response as one short block: the target directories and their file count, the spec type, and each of the five steps as run or skip with its reason in a few words. For a brownfield run also write `mode: brownfield` to `state.md`, which is how `/forge:resume` knows.

Then go on to the first step that runs, without a question, unless one of these holds. If one does, ask once via `AskUserQuestion` with the plan in the question and the options `go` | `change a step` | `abort`:

- the target is unclear: no name in the request has a hit and no path was given, or the hits fall in more than three unrelated areas;
- two spec types fit the request;
- the work is pre-divided (that question is the one in "Pre-divided work" below);
- the plan is expensive: a survey over more than about 2,000 source files, or a brownfield run. For brownfield, state the cost: one or more flow-mapper runs (about 10 minutes and 200k subagent tokens each on a large scope) and a hop-by-hop interview, for a `flow-delta.json` that only Foundry reads;
- a flag contradicts the first look.

Correct a plan that turns out wrong when the evidence arrives: if the survey shows the change is not text only, or the interview brings in a dependency nobody named, run the skipped step then and add a line to `run-plan.md` saying what changed and why.

### Pre-divided work

This check is part of the first look on every run. Some requests arrive already divided: a change pack of cards, a set of tickets, a folder of per-feature briefs, each unit with its own description and its own done-when list. Read the `--context` file, and any directory or index file the request names, far enough to tell. The work is pre-divided when there are 3 or more units and each has its own acceptance or done-when lines. Also read what the source says about how the units are built: instructions such as "one card per run" or "each ticket is its own spec" are the author's answer, so report them to the user.

When the work is pre-divided, ask the user via `AskUserQuestion` before the survey, because the answer decides what there is to survey:

- `one spec per unit`: the first option when the source says to build unit by unit, or when the units together would exceed about 40 requirements. This run specs one unit, the first in dependency order unless the user names another, and lists the rest in `state.md` and in its closing message for later runs. A unit that is already a complete spec (requirements with done-when lines a builder can check) needs no forge run: say so, and tell the user it can go straight to the builder.
- `one spec per group`: the user names the groups (for example backend units and UI units); this run specs the first group and lists the rest for later runs.
- `one combined spec`: one spec over every unit. State the expected size (units × their done-when lines) and that a builder may take it as one long sequential build.
- `abort`

Record the answer in the transcript and in `state.md` as `unit_plan:`, so that a resumed session has it. Whether the order the units are listed in is a build order is settled when the spec is written, as the section "Build order" in `phases/spec.md` says.

## Phase execution order

The session prompt describes the survey and the synthesis in full. The later phases are in three files in the session directory (`phases/research.md`, `phases/interview.md`, `phases/spec.md`), so that they are still on disk when the conversation has been summarized or the session is resumed. The session prompt's section "The later phases" says which file to read before which phase, and "the session prompt" below means the prompt and those files together. This is the order, and what the run plan can switch off:

- **Run plan:** a first look at the request and its target code, which decides the steps below.
- **Survey:** survey agents map the target directories, and trace the request through them. *Run plan: survey, request trace.*
- **Synthesis:** read the survey files, write `reality.md`. *The section "Phase: synthesis" says when it runs.*
- **Research:** online research into the dependencies and external APIs the request adds or leans on. *Run plan: research.*
- **Implicit facts:** the deployment, scale, runtime, version, security and network facts the user assumes, read from `reality.md` where possible and asked only where the answer would change this spec.
- **Interview:** the decisions only the user can make, asked one at a time; the rest as blocks of defaults. *Run plan: interview depth.*
- **Spec:** write the spec when the user gives the word, typed tables included; code attaches the transcript appendix.
- **Cold read:** size the spec, and have a reader with no interview context find what a builder would have to guess.
- **Spec review:** the adversarial reviewer checks the spec against the transcript and writes `spec-review.json`; a block returns to the interview.
- **Validation:** file and symbol references, coverage, then `forge validate`, the gate in code.

The survey looks inward (what this codebase is), research outward (whether what it depends on is current), and the implicit facts phase at the environment the user takes for granted. All three feed the interview.

## Spec type detection

Every run has one of four types, because the type shapes the survey and a MIGRATION carries extra duties. The first look decides it, from this table:

| Type | When | Examples |
|---|---|---|
| `GREENFIELD` | Building something new that doesn't exist yet | "add a workloads page", "new auth endpoint", "new dashboard widget" |
| `MIGRATION` | Converting/porting/replacing an existing artifact into a new form | "convert legacy tests to ginkgo v2", "migrate from REST to gRPC", "port the go bindings to python", "rewrite the parser in Rust" |
| `BUG_FIX` | Fixing specific broken behavior | "certificate rotation loses old cert on failure", "race in the cache invalidation" |
| `REFACTOR` | Restructuring code without changing external behavior | "extract auth middleware into its own package", "split the god-struct into services" |

**Detection trigger phrases** in the user's initial prompt or interview answers:
- MIGRATION: "convert", "migrate", "port", "replace existing X with", "rewrite Z into Y format", "move from A to B"
- BUG_FIX: "fix", "broken", "doesn't work", "race", "regression", "leak", audit finding references (C-N, H-N, M-N)
- REFACTOR: "extract", "split", "consolidate", "restructure", "reorganize", "clean up"
- GREENFIELD: default if none of the above apply

When two types fit the request, ask which one it is; that is one of the reasons the run plan is put to the user. What to do when an interview answer casts doubt on the type is in the interview phase, under "Spec type classification". Tell the user when the type changes, because it changes what the spec has to hold.

The extra duties of a MIGRATION (a full source inventory and a destination naming rule) are in the interview phase, under "If spec_type is MIGRATION".

## Survey rules

The run plan says whether the survey runs, with how many agents, and over which directories. The session prompt's section "Phase: survey" holds the agent prompts and says how they are put together and spawned. When the survey is off, go on to the next step the run plan switched on.

**Request trace (when the run plan switches it on).** A survey that only describes the codebase misses the cases where the request assumes something the code does not do. The block below covers them. Fill in `<feature name>` and `<dir>` (the session directory) and leave the rest as it stands; the section "Phase: survey" says where it goes in each survey prompt. The block names the files that hold the request, because a survey agent sees neither this conversation nor the session prompt, and a request typed again for it would lose some of the user's words.

```
REQUEST TRACE. The user's request is for: <feature name>. `forge init` saved what the user said about it in the session directory. Before you trace anything, read `<dir>/request.md` (what the user asked of this run, in their words) and `<dir>/context.md` (the document they supplied), whichever of the two exist. When neither does, the feature name is the whole request.
Within your area, follow the code paths this request will touch, from where each starts (route, handler, command, job, page) to where it ends (query, write, render, external call). Then add a section "## Request vs code" to your file listing, each with file:line:
- what the request, or a document it cites, assumes that the code does not do today (a field that never reaches the caller, a check that only runs on another path, a symbol that does not exist or has moved);
- code the request would change that nothing calls or renders;
- the existing function, type or component each part of the request should reuse or mirror.
Write "none found" when a list is empty, so that it is not taken for a part you skipped. Report only what you read in the code.
```

The synthesis phase collects these findings in `reality.md`, and the interview rule "Ask only what only the user can answer" says how each mismatch is put to the user.

## Finalization

When the user gives the word to finalize (the interview rule "Finish when the decisions are made" says when that is), read `phases/spec.md` in the session directory and follow its finalization sequence, from the spec body to `<promise>SPEC FORGED</promise>`. It is the only copy of the steps, and it also says what is allowed while finalizing.

---

## Brownfield

The brownfield run is deprecated and no longer maintained. It still works, and applies only when the run plan switched the flow delta on. Before the survey, read `${CLAUDE_PLUGIN_ROOT}/references/brownfield.md` in full and follow it: it replaces the survey with a flow map and the interview with a hop-by-hop one, adds to the spec and the validation, and leaves the other phases as they are. On any other run leave that file unread, because its instructions contradict the phases such a run follows.

That file calls the phases by older labels: `R0` is the survey, `R1` the synthesis, `R1.5` the research, `R2` the interview, `R3` the spec and `R4` the validation.

The `flow-mapper` it spawns in place of the survey takes its model from forge's `model` option, like the spec reviewer: use the `model` the `forge init` line printed (or `forge status`, after a resume), as the file's note "Model for this spawn" says.
