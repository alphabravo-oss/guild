---
description: "Start a codebase-aware specification interview for a feature"
argument-hint: "FEATURE_NAME [--context FILE] [--output-dir DIR] [--no-survey] [--focus DIRS] [--first-principles] [--standard] [--brownfield] [--greenfield] [--cosmetic]"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/forge:*)", "Bash(python3:*)", "Bash(find:*)", "Bash(wc:*)", "AskUserQuestion", "Read", "Write", "Edit", "Glob", "Grep", "Agent"]
disable-model-invocation: "true"
---

# Forge Plan Command

```!
"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root "${CLAUDE_PROJECT_DIR:-$PWD}" init $ARGUMENTS
```

The command above printed one JSON line. If `ok` is false, show `stop` and end here. Otherwise **Read the file it names as `read` in full, now**: it is the session prompt for this session, and `dir` is the session directory.

**Then hand forge's `model` option to code.** Run the command below exactly as written, changing only `<dir>` to the session directory. The text between the single quotes is the option as this file received it; do not read it, correct it or leave it out.

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root "${CLAUDE_PROJECT_DIR:-$PWD}" model-option --dir <dir> --value '${user_config.model}'
```

If `ok` is false, show `stop` and end here. Otherwise code keeps the value for the session: `forge review-brief` and `forge status` print the model for the two spawns that take it (the spec reviewer at R3.5, and the flow-mapper on a brownfield run). You never decide what the option means.

You are now conducting a codebase-aware specification interview. Follow that prompt exactly.

**forge's code steps.** `forge <command>` below means `"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root <project root> <command> --dir <dir>`. Each prints one JSON line; read `ok` in it, and when it is false read `error` and fix what it names. They are the only way to record an answer (`answer`), read the decision ledger (`ledger`), learn the session's phase and spawn model (`status`), size the spec (`size`), attach the transcript appendix (`appendix`), check a review (`review-brief`, `review`), run the gate (`validate`), write the handoff (`handoff`) and write the run's report (`report`). Do not call the scripts behind them directly, and do not write `transcript.md`, `decisions.md` or the spec's appendix yourself.

## RUN PLAN (R-pre)

Before R0, decide which steps this run needs. There is no single mode to pick. Each step below is switched on or off by what a first look at the request and the code shows, and the result is the **run plan**. The session prompt's phases take from it whether they run, how many agents they use, and what they cover.

**Why steps and not modes.** What a run needs depends on what the request touches, not on the size of the repository: a new service inside a large monorepo is still new, a small repository with real code still needs its request trace, and a one-line copy change needs neither a full survey nor research.

### First look (you do this yourself, with Grep, Glob and Read; no agents)

Keep it to a few minutes. Its only job is to make the five decisions below.

1. **The request.** The feature name, the `--prompt` text and the `--context` file together.
2. **Pre-divided work.** Run the PRE-DIVIDED WORK check below. Its answer can change how many specs this run writes, so it comes first.
3. **The target.** The directories this request will touch. Take them from `--focus` when given, then from paths the request names, then by searching the code for the names the request uses (routes, commands, components, tables, config keys, error text) and taking the directories with hits. Note every name that has no hit: those are things the request adds. Count the source files in the target directories only, with the command below, never in the whole repository.
   ```bash
   find <target dirs> -type f \( -name "*.go" -o -name "*.ts" -o -name "*.tsx" -o -name "*.js" -o -name "*.jsx" -o -name "*.py" -o -name "*.rs" \) \
     -not -path "*/vendor/*" -not -path "*/node_modules/*" -not -path "*/target/*" -not -path "*/__pycache__/*" \
     -not -name "*_test.go" -not -name "*.test.ts" -not -name "*.test.tsx" -not -name "*.spec.ts" \
     | wc -l
   ```
4. **The spec type**, from the request, using the table in SPEC TYPE DETECTION below. It is decided here, before the survey, because it changes what the survey looks for. Write it to `state.md` as `spec_type:`.
5. **Dependencies.** Whether the request names a library, service, protocol or external API, and whether the project's manifests (go.mod, package.json, pyproject.toml, Cargo.toml or equivalent) already declare it.

### The five decisions

| Step | Run it when | Otherwise |
|---|---|---|
| **Survey (R0)** | The target holds code. Scope every survey agent to the target directories, not the repository. More than 20 source files in the target: four survey agents, one per area. 20 or fewer: one survey agent that writes all four survey files. | The target is a new directory in an existing repository: one survey agent reads the nearest sibling (the closest existing service, package or page of the same kind) for the conventions the new code must follow, and writes `survey/architecture.md` only. The repository is empty: skip R0, as `--no-survey` does. |
| **Request trace (R0)** | At least one name from the request has a hit in the code, so the request changes or builds on something that exists. See SURVEY RULES → Request trace. | Nothing the request names exists yet, or the change is text only (copy, docs, a styling value, a version bump with no API change). |
| **Research (R1.5)** | The request adds a dependency the manifests do not declare, upgrades one, or relies on an external API, a protocol, or library behaviour that differs between versions. Research those claims and nothing else. | Skip R1.5, and write one line under `## Research Findings` in `reality.md` saying it was skipped and why. |
| **Interview depth (R2)** | Always runs. Start with the request-vs-code mismatches and the decisions the request leaves open, in that order. | When the first look and the survey leave three or fewer open decisions (typical of a text-only change or a narrow bug fix), ask those, confirm scope and acceptance in one question, and offer to finalize. Do not fill rounds with the general question progression. |
| **Flow delta (V3 brownfield)** | Only when the user passed `--brownfield` or asks for it. Then follow the BROWNFIELD section at the end of this file, which replaces R0 and R2. | Never chosen by the first look. Suggest it only when both hold: the user has said the spec will be built with Foundry, and the request is one flow with one place it attaches to the existing code. |

R1 SYNTHESIZE runs whenever a survey ran. R1.75, R3, R3.4, R3.5 and R4 always run; R1.75 asks only about the environment facts that bear on the request, so on a text-only change it may ask nothing.

**The spec type shapes the survey.** Add one of these lines to each survey prompt:

- `BUG_FIX`: "Find where the reported behaviour happens. Report what the code does on that path today, with file:line, and which existing test covers the path or should have."
- `MIGRATION`: "List every source artifact that must be ported (grep for them; give the command you used), as the candidate source inventory."
- `REFACTOR`: "For every symbol to be moved or reshaped, list its callers and its tests, and the public surface that must not change."
- `GREENFIELD`: "Report where the new work attaches to existing code, and the nearest existing code of the same kind to mirror."

**Why the flow delta is opt-in.** `flow-delta.json` is read only by Foundry's V3 packet mode; trowel and any other builder read `spec.md` alone. Its interview assumes one entrypoint and one chain of hops, which does not describe work made of several independent changes. What a brownfield run finds that others would miss, places where the request assumes something the code does not do, the request trace finds too.

### Flags fix steps; the first look decides the rest

| Flag | Fixes |
|---|---|
| `--standard` | Survey and request trace on. |
| `--greenfield` | Request trace off. The survey reads only for conventions. |
| `--cosmetic` | Request trace off, research off, short interview. |
| `--brownfield` | Flow delta on (V3). |
| `--no-survey` | Survey, request trace and research off. |

When a flag contradicts the first look (`--cosmetic` on a request that changes behaviour, `--greenfield` on a request that names code which exists), keep the flag and ask the question below.

### Show the plan, and ask only when it matters

Write the run plan to `{survey_dir}/run-plan.md` and to `state.md` under `run_plan:`, and print it in your response as one short block: the target directories and their file count, the spec type, and each of the five steps as run or skip with its reason in a few words. For a brownfield run also write `mode: brownfield` to `state.md`.

Then go on to the first step that runs, without a question, unless one of these holds. If one does, ask once via `AskUserQuestion` with the plan in the question and the options `go` | `change a step` | `abort`:

- the target is unclear: no name in the request has a hit and no path was given, or the hits fall in more than three unrelated areas;
- two spec types fit the request;
- the work is pre-divided (that question is the one in PRE-DIVIDED WORK);
- the plan is expensive: a survey over more than about 2,000 source files, or a brownfield run. For brownfield, state the cost: one or more flow-mapper runs (about 10 minutes and 200k subagent tokens each on a large scope) and a hop-by-hop interview, for a `flow-delta.json` that only Foundry reads;
- a flag contradicts the first look.

A plan that turns out wrong is corrected when the evidence arrives, not defended: if the survey shows the change is not text only, or the interview brings in a dependency nobody named, run the skipped step then and add a line to `run-plan.md` saying what changed and why.

**If the flow delta is off:** follow the pipeline documented below (R0 → R4) with the steps the run plan switched on. Skip the BROWNFIELD section and do not read its reference file.

**If the flow delta is on:** follow the BROWNFIELD section at the end of this file. The other phase sections remain as reference for the parts V3 does not override (R1 SYNTHESIZE, R1.5 RESEARCH, R4 VALIDATE are all shared).

### PRE-DIVIDED WORK (first look step 2, every run)

Some requests arrive already divided: a change pack of cards, a set of tickets, a folder of per-feature briefs, each unit with its own description and its own done-when list. Read the `--context` file, and any directory or index file the request names, far enough to tell. The work is pre-divided when there are 3 or more units and each has its own acceptance or done-when lines. Also read what the source says about how the units are built: instructions such as "one card per run" or "each ticket is its own spec" are the author's answer and you report them.

When the work is pre-divided, ask the user via `AskUserQuestion` before anything else is spent:

- `one spec per unit` — the first option when the source says to build unit by unit, or when the units together would exceed about 40 requirements. This run specs one unit, the first in dependency order unless the user names another, and lists the rest in `state.md` and in its closing message for later runs. A unit that is already a complete spec (requirements with done-when lines a builder can check) needs no forge run: say so, and tell the user it can go straight to the builder.
- `one spec per group` — the user names the groups (for example backend units and UI units); this run specs the first group and lists the rest for later runs.
- `one combined spec` — one spec over every unit. State the expected size (units × their done-when lines) and that a builder may take it as one long sequential build.
- `abort`

Record the answer in the transcript and in `state.md` as `unit_plan:`.

**Order is a requirement only when someone said so.** A list the source merely prints in some order is not a build order; the rule for the spec's `## Build Order` section is in `phases/spec.md`, under BUILD ORDER.

## PHASE EXECUTION ORDER

The session prompt you just read describes R0 and R1 in full and names a file to read before each later phase (`phases/research.md`, `phases/interview.md`, `phases/spec.md` in the session directory); "the session prompt" below means the prompt and those files together. **Read each file when you reach its phase, before doing anything in it.** Everything from R1.5 on, the finalization sequence included, is in those files and not in this command, so it is still on disk when the conversation has been summarized or the session is resumed. This is the order, and what the run plan can switch off.

- **R-pre: RUN PLAN** — first look at the request and its target code; decides the steps below (see RUN PLAN above).
- **R0: SURVEY** — survey agents map the target directories, and trace the request through them. *Run plan: survey, request trace.*
- **R1: SYNTHESIZE** — read the survey files, write `reality.md`. Runs when a survey ran.
- **R1.5: RESEARCH** — online research into the dependencies and external APIs the request adds or leans on. *Run plan: research.*
- **R1.75: IMPLICIT-FACT EXTRACTION** — the deployment, scale, runtime, version, security and network facts the user assumes; read from `reality.md` where possible, asked only where the answer would change this spec.
- **R2: INTERVIEW** — the decisions only the user can make, asked one at a time; the rest as blocks of defaults.
- **R3: SPEC** — write the spec when the user says "done", typed tables included; code attaches the transcript appendix.
- **R3.4: COLD READ** — size the spec, and have a reader with no interview context find what a builder would have to guess.
- **R3.5: SPEC REVIEW (PROBE-01)** — the adversarial reviewer checks the spec against the transcript and writes `spec-review.json`; a block returns to R2.
- **R4: VALIDATE** — file and symbol references, coverage, then `forge validate`, the gate in code.

R0 looks inward (what this codebase is), R1.5 outward (whether what it depends on is current), R1.75 at the environment the user takes for granted. All three feed R2.

## SPEC TYPE DETECTION (R-pre first look)

During the R-pre first look, before any survey agent is spawned, classify this feature as one of four types and record the type in `state.md` and in the JSON spec. Every run has one: it shapes the survey, and a MIGRATION carries extra duties.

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

Ask an explicit classification question using AskUserQuestion when two types fit the request (it is one of the reasons the run plan is put to the user). If an interview answer later shows the type was wrong, correct `state.md` and say so.

MIGRATION specs have extra duties in R2 (a full source inventory and a destination naming rule); the session prompt lists them under "IF spec_type IS MIGRATION".

## SURVEY RULES (R0)
- The run plan (R-pre) says whether the survey runs, with how many agents, and over which directories. The session prompt's PHASE R0 holds the agent prompts and says how each is put together: the shared opening with the target directories as scope, the area prompt, the spec-type line from the run plan, and the REQUEST TRACE block below when the trace is on.
- Spawn survey agents with `subagent_type: "general-purpose"`, not `Explore`: a survey agent reads whole function bodies and writes its own file, and an Explore agent does neither.
- When the plan calls for four agents, spawn them in a single message so they run in parallel.
- Wait for every survey agent to complete before R1. R1 reads whichever survey files exist.

**If `--no-survey` was passed, or the run plan skips the survey:** skip R0 and R1. Go to the next step the run plan switched on.

**Request trace (when the run plan switches it on).** A survey that only describes the codebase misses the cases where the request assumes something the code does not do. So add the block below to the end of each survey prompt, with the user's request (the feature description and the `--prompt` text) filled in:

```
REQUEST TRACE. The user wants: <request>.
Within your area, follow the code paths this request will touch, from where each starts (route, handler, command, job, page) to where it ends (query, write, render, external call). Read the code; do not infer from names. Then add a section "## Request vs code" to your file listing, each with file:line:
- what the request, or a document it cites, assumes that the code does not do today (a field that never reaches the caller, a check that only runs on another path, a symbol that does not exist or has moved);
- code the request would change that nothing calls or renders;
- the existing function, type or component each part of the request should reuse or mirror.
Write "none found" when a list is empty. Report only what you read in the code.
```

R1 copies every "Request vs code" finding into `reality.md`, and in R2 each mismatch becomes a question to the user; the session prompt's R1 and interview rule 4 say how.

## FINALIZATION

When the user says "done", "finalize", "finished", or similar, read `phases/spec.md` in the session directory if you have not, and follow its **FINALIZATION SEQUENCE**. It is the only copy of the steps: the spec body, `forge appendix`, the cold read, the spec review, `forge validate --seal`, the JSON spec, the report, the build handoff, and `<promise>SPEC FORGED</promise>`. It also says what is allowed while finalizing: spec documents only, no change to the project's code.

---

## BROWNFIELD (flow delta on)

Applies only when the R-pre run plan switched the flow delta on, which happens only when the user passed `--brownfield` or asked for it. **Before R0, read `${CLAUDE_PLUGIN_ROOT}/references/brownfield.md` in full and follow it**: it replaces R0 (flow-map) and R2 (hop-by-hop interview) and adds to R3 and R4. Do not read it on any other run.

The `flow-mapper` spawn in its R0 step 1 takes its model from forge's `model` option, like the spec reviewer: use the `model` that `forge status` prints, as that step says.
