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

The command above printed one JSON line. If `ok` is false, show `stop` and end here. Otherwise **Read the file it names as `read` in full, now**: it is the setup script's prompt for this session, and `dir` is the session directory.

You are now conducting a codebase-aware specification interview. Follow that prompt exactly.

**forge's code steps.** `forge <command>` below means `"${CLAUDE_PLUGIN_ROOT}/scripts/forge" --root <project root> <command> --dir <dir>`. Each prints one JSON line; read `ok` in it, and when it is false read `error` and fix what it names. They are the only way to record an answer (`answer`), read the decision ledger (`ledger`), size the spec (`size`), check a review (`review-brief`, `review`), run the gate (`validate`), write the handoff (`handoff`) and write the run's report (`report`). Do not call the scripts behind them directly, and do not write `transcript.md` or `decisions.md` yourself.

## RUN PLAN (R-pre)

Before R0, decide which steps this run needs. There is no single mode to pick. Each step below is switched on or off by what a first look at the request and the code shows, and the result is the **run plan**. Where the run plan and the setup script's text disagree about whether a step runs, how many agents it uses, or what it covers, the run plan wins.

**Why steps and not modes.** The old modes (`standard`, `greenfield`, `cosmetic`) ran the same pipeline and differed by one switch, and they were picked from the wrong evidence: a count of every source file in the repository, with 20 as the line. A new service inside a large monorepo was never treated as new, a 15-file repository with real code lost its request trace, and a one-line copy change paid for a full survey and a research pass. "Greenfield" was also both a mode and a `spec_type`, which mean different things.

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
| **Survey (R0)** | The target holds code. Scope every survey agent to the target directories, not the repository. More than 20 source files in the target: the 4 Explore agents. 20 or fewer: one Explore agent that writes all four survey files. | The target is a new directory in an existing repository: one Explore agent reads the nearest sibling (the closest existing service, package or page of the same kind) for the conventions the new code must follow, and writes `survey/architecture.md` only. The repository is empty: skip R0, as `--no-survey` does. |
| **Request trace (R0)** | At least one name from the request has a hit in the code, so the request changes or builds on something that exists. See SURVEY RULES → Request trace. | Nothing the request names exists yet, or the change is text only (copy, docs, a styling value, a version bump with no API change). |
| **Research (R1.5)** | The request adds a dependency the manifests do not declare, upgrades one, or relies on an external API, a protocol, or library behaviour that differs between versions. Research those claims and nothing else. | Skip R1.5, and write one line under `## Research Findings` in `reality.md` saying it was skipped and why. This replaces the setup script's rule that R1.5 always runs with at least one researcher. |
| **Interview depth (R2)** | Always runs. Start with the request-vs-code mismatches and the decisions the request leaves open, in that order. | When the first look and the survey leave three or fewer open decisions (typical of a text-only change or a narrow bug fix), ask those, confirm scope and acceptance in one question, and offer to finalize. Do not fill rounds with the general question progression. |
| **Flow delta (V3 brownfield)** | Only when the user passed `--brownfield` or asks for it. Then follow the BROWNFIELD section at the end of this file, which replaces R0 and R2. | Never chosen by the first look. Suggest it only when both hold: the user has said the spec will be built with Foundry, and the request is one flow with one place it attaches to the existing code. |

R1 SYNTHESIZE runs whenever a survey ran. R1.75, R3, R3.5 and R4 always run.

**The spec type shapes the survey.** Add one of these lines to each survey prompt:

- `BUG_FIX`: "Find where the reported behaviour happens. Report what the code does on that path today, with file:line, and which existing test covers the path or should have."
- `MIGRATION`: "List every source artifact that must be ported (grep for them; give the command you used), as the candidate source inventory."
- `REFACTOR`: "For every symbol to be moved or reshaped, list its callers and its tests, and the public surface that must not change."
- `GREENFIELD`: "Report where the new work attaches to existing code, and the nearest existing code of the same kind to mirror."

**Why the flow delta is opt-in.** `flow-delta.json` is the one output only brownfield produces, and only Foundry's V3 packet mode reads it; trowel and any other builder read `spec.md` alone. Its interview assumes one entrypoint and one chain of hops, which does not describe work made of several independent changes. Across seven recorded brownfield runs the user asked to skip the hop-by-hop walk in five, and six of the seven flow graphs filled to the node cap whatever the size of the scope. What those runs did gain, findings where the request assumed something the code does not do, comes from reading the code before the interview, and the request trace keeps that.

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

**Order is a requirement only when someone said so.** The spec's `## Build Order` section holds only dependencies the user or a source document stated, each cited, or the one line "None — no build order was requested; the builder plans its own." Forge no longer writes implementation phases of its own. In a combined or grouped spec, write the dependencies between units exactly as the source and the user state them: "card 50 needs card 54" is a dependency; a list the source merely prints in some order is not. Never write "in that order" over a whole list because the units were listed, numbered, or walked through in that order during the interview. If the source demands a strict total order, quote the sentence and cite it. A builder reads a total order as "this cannot be split or run in parallel", so an order nobody asked for costs the user a slower and less reliable build.

## PHASE EXECUTION ORDER

The setup script's prompt above describes R0 and R1 in full and names a file to read before each later phase (`phases/research.md`, `phases/interview.md`, `phases/spec.md` in the session directory); "the setup script's prompt" below means the prompt and those files together. **Read each file when you reach its phase, before doing anything in it.** This is the order, and what the run plan can switch off.

0. **R-pre: RUN PLAN** — first look at the request and its target code; decides the steps below (see RUN PLAN above).
1. **R0: SURVEY** — Explore agents map the target directories, and trace the request through them. *Run plan: survey, request trace.*
2. **R1: SYNTHESIZE** — read the survey files, write `reality.md`. Runs when a survey ran.
3. **R1.5: RESEARCH** — online research into the dependencies and external APIs the request adds or leans on. *Run plan: research.*
4. **R1.75: IMPLICIT-FACT EXTRACTION** — the deployment, scale, runtime, version, security and network facts the user assumes; found in `reality.md` where possible, asked otherwise.
5. **R2: INTERVIEW** — the decisions only the user can make, asked one at a time; the rest as blocks of defaults.
6. **R3: SPEC** — write the spec when the user says "done", typed tables included.
6.5. **R3.4: COLD READ** — size the spec, and have a reader with no interview context find what a builder would have to guess (FINALIZATION SEQUENCE step 4.2).
7. **R3.5: SPEC REVIEW (PROBE-01)** — the adversarial reviewer checks the spec against the transcript and writes `spec-review.json`; a block returns to R2 (step 4.5).
8. **R4: VALIDATE** — file and symbol references, coverage, then `forge validate`, the gate in code (step 5).

R0 looks inward (what this codebase is), R1.5 outward (whether what it depends on is current), R1.75 at the environment the user takes for granted. All three feed R2.

## SPEC TYPE DETECTION (R-pre first look) — MANDATORY

During the R-pre first look, before any survey agent is spawned, you MUST classify this feature as one of four types and record the type in `state.md` and in the final `spec.md` frontmatter:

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

Ask an explicit classification question using AskUserQuestion when two types fit the request (it is one of the reasons the run plan is put to the user). If an interview answer later shows the type was wrong, correct `state.md` and say so. The setup script's R2 text calls classification the "mandatory first step" of the interview; on a run with a run plan it has already happened, so in R2 only confirm it when an answer casts doubt on it.

MIGRATION specs have extra duties in R2 (a full source inventory and a destination naming rule); the setup script's prompt lists them under "IF spec_type IS MIGRATION".

## SURVEY RULES (R0)
- The run plan (R-pre) says whether the survey runs, with how many agents, and over which directories. Give every survey agent the target directories as its scope and the spec-type line from the run plan.
- When the plan calls for the 4 Explore agents, spawn them in a SINGLE message (parallel execution)
- Use `subagent_type: "Explore"` for each
- Each agent writes to the survey directory specified in SESSION INFORMATION
- Wait for every survey agent to complete before proceeding to R1. R1 reads whichever survey files exist

**If `--no-survey` was passed, or the run plan skips the survey:** skip R0 and R1. Go to the next step the run plan switched on.

**Request trace (when the run plan switches it on).** A survey that only describes the codebase misses the cases where the request assumes something the code does not do. So add the block below to the end of each survey prompt, with the user's request (the feature description, and the `--context` summary when there is one) filled in:

```
REQUEST TRACE. The user wants: <request>.
Within your area, follow the code paths this request will touch, from where each starts (route, handler, command, job, page) to where it ends (query, write, render, external call). Read the code; do not infer from names. Then add a section "## Request vs code" to your file listing, each with file:line:
- what the request, or a document it cites, assumes that the code does not do today (a field that never reaches the caller, a check that only runs on another path, a symbol that does not exist or has moved);
- code the request would change that nothing calls or renders;
- the existing function, type or component each part of the request should reuse or mirror.
Write "none found" when a list is empty. Report only what you read in the code.
```

In R1, copy every "Request vs code" finding into `reality.md` under a heading of that name, with duplicates merged. In R2, each mismatch becomes a question to the user (what should the spec do about it) before the spec can be finalized; a mismatch is never settled silently in the spec. A run whose plan switched the trace off skips this.

## RESEARCH IN THE INTERVIEW (R1.5 → R2)

- **Do not ask what research settled.** If R1.5 verified that a library moved an API, ask the question that follows from it ("the SSE extension is now a separate package: stay on 1.9 for this feature, or migrate?"), not the one it answered.
- **Bring conflicts to the user.** When research contradicts what the user assumes, say so and ask: "You mentioned X; the current docs show Y. Which way?"
- Each researcher uses 20 to 40k tokens in its own context. You read only the findings summary in `reality.md`.

## FINALIZATION — CRITICAL

When the user says "done", "finalize", "finished", or similar. This is the one authoritative copy of the sequence; the setup script's prompt points here.

**Allowed:** reading any file; writing the spec, the JSON spec and the progress file; Glob and Grep to check references; running `forge` commands; spawning the cold reader and the spec reviewer; AskUserQuestion for what those two raise; deleting the state file.

**Forbidden:** any other command or agent; any change to the project's code; any implementation. You are writing spec documents only.

### FINALIZATION SEQUENCE:
1. **Read `transcript.md` in full** — its bytes for the Appendix, its A-NNN index for citations.
2. Generate the spec body from the PHASE R3 template (`phases/spec.md`; read it now if you have not) — every Locked item quoted and cited; every other bullet cited via `[from A-NNN]` / `[derived from A-NNN]` / `[from survey/...]`.
2.5. **Synthesize the three typed tables from the transcript** (`## Global Invariants`, `## State Transitions`, `## Contracts`) before writing the body, as spec rules 19 to 22 in the setup script's prompt say: Locked-only `[from A-NNN]` citations, a sentinel row for an empty table, and no row that paraphrases the section's own prose.
3. **Append the Appendix.** After `## Codebase References`, add a horizontal rule, the heading `## Appendix: Interview Transcript (EMBEDDED VERBATIM)`, the line `> This is the source of truth. Every citation marker in the spec above resolves to an answer block below.`, and then the full content of `transcript.md`, byte for byte: every Q-NNN and A-NNN block, the file header, no truncation, no summary.
4. Write the draft spec (body + appendix) to the canonical spec path in one Write call.
4.2. **Run the R3.4 cold read.** Everyone who wrote this spec sat through the interview, so its gaps are invisible to them. This step finds what a builder, who gets only the spec and the repository, would have to make up, while the user is still here to answer.

   a. **Size the spec.** Run `forge size` and show the user its `line`. It writes `{SESSION_DIR}/spec-size.json`. It is the measure trowel takes before it plans a build. Most real specs are over one builder's budget, and that alone is fine: the build is split into slices. The read figure counts every file under a directory the spec names, so a spec that names whole directories shows a very large number; do not present that as a problem.

   b. **Spawn the cold reader**, unless the size shows 10 or fewer requirements (then skip to d). Use `subagent_type: "forge:build-reader"`, or pass the full content of `${CLAUDE_PLUGIN_ROOT}/agents/build-reader.md` as the prompt. Give it the spec path, the project root and the session directory, and nothing from the interview: no summary, no hints about what to look for. Pass no `model` parameter; its frontmatter decides. It writes `{SESSION_DIR}/cold-read.json`.

   c. **Check each finding before it reaches the user.** A reader's mistakes come back sounding as sure as its findings. For each one: confirm `spec_text` is in the spec, and for a finding about code open the file at the line given and confirm it shows what the finding says. Drop a finding that fails either check, and say in your response how many you dropped. Apply `stale_refs` to the spec directly; a corrected line number needs no question.

   d. **Turn what is left into decisions**, sorted by interview rule 4:
      - `code_mismatch` and `conflict`: always an individual question. Show the user the spec's words and what the code does, or the two statements that collide.
      - `guess`, `untestable`, `missing_failure`: an individual question when the options differ in what the user gets; otherwise a line in one block of defaults.
      - `not_buildable`: always an individual question, because a builder that is handed one spends fix rounds on it and then reports it unmet. Say what a builder cannot do about it, and offer: keep it as a manual step for a person (it moves, with its citation, to `## Manual Steps` and gets an `MS-NNN` ID in place of its own); rewrite it as something a build can check (ask what); or drop it.
      - `forced_sequence`: ask whether the order is required. Quote the text, name the requirements it binds, and say what it costs: a builder takes a total order to mean the work cannot be split or run in parallel, so the spec is built by one builder however large it is. Options: keep the order as written | keep only the dependencies that are real (you list them) | remove it.
      - **Size.** Ask about splitting the spec when the new-code measure is more than twice the budget (`new_times_budget` above 2 in `spec-size.json`, about 150 requirements), or when the spec is over budget and the user has just kept a forced sequence. Offer: split into several specs (propose the groups: user stories that share no files and do not depend on each other), which finalizes the first group in this run and lists the rest for later runs | keep one spec.

      Record every question and answer with `forge answer`, so the requirements that change have an answer to cite. Every question and default written here follows interview rule 4 (b) and (c): one decision per sentence, and each one looked up with `forge ledger` before it is sent. A cold-read default is as likely to collide with an interview answer as with the spec.

   e. **Regenerate the spec** (steps 1 to 4) when any answer changed it. If the first pass had a `conflict` or `code_mismatch` finding, run the cold reader once more on the new draft, and handle its findings the same way. Never run it a third time: list whatever is still open in your closing message under "Known open points", so the user starts the build knowing them.

   Skip 4.2 only for a spec with `spec_format_version` below v2.1, which also skips R3.5.

4.5. **Run the R3.5 spec-review gate (PROBE-01 — `spec_format_version: v2.1`+ only)**, as PHASE R3.5 in the setup script's prompt describes: ask `forge review-brief` for the mode, spawn the spec-reviewer, check its `spec-review.json` with `forge review`, and on a block return to R2. The one thing decided here is the model for the spawn.

   **Model for this spawn — forge's `model` user config option.** The configured value is substituted between the arrows on the line below. Read what is actually sitting between them, then follow whichever of the three cases matches. The arrows are delimiters only and are never part of the value.

   → ${user_config.model} ←

   - **Nothing between the arrows** — or an unsubstituted `${...}` placeholder still sitting between them, meaning the option is not declared in this installed build: the option is unconfigured. Spawn `spec-reviewer` with **no `model` parameter at all**. Never pass `model=""`; an unset option substitutes as an empty string, and an empty string at a spawn is a malformed spawn rather than a no-op. The agent's own frontmatter pin governs, and behavior is byte-identical to a build that never had this option.
   - **Exactly one of `opus`, `sonnet`, `haiku`, `fable`, `inherit`:** pass that value as the `model` parameter on this Agent spawn. This spawn and the `foundry:flow-mapper` spawn at V3 R0 (BROWNFIELD section below) are the only two spawns in this command that take their model from the option. No other spawn does — `forge:researcher` (R1.5) keeps its own frontmatter pin, and R0's four `Explore` surveyors and this main thread keep inheriting the session model.
   - **Anything else:** refuse. Do not spawn, and do not guess at a nearest match. Report to the user:

     `forge model option: "<value>" is not an accepted value. Accepted values are: opus, sonnet, haiku, fable, inherit.`

     R3.5 does not run until the option is corrected or cleared, so `<promise>SPEC FORGED</promise>` stays unreachable.

   Naming a model the consumer cannot reach does not break the spawn: Claude Code runs the subagent on the newest permitted version of that family, or on the inherited model when the allowlist permits none, and warns — the gate still runs either way.

   **Record the spawn.** Before spawning, state the resolved outcome in your response — `spawning spec-reviewer with model=<value>` when you are passing one, or `spawning spec-reviewer with no model parameter (option unset)` when you are not. Forge ships no MCP server and so writes no spawn log; this line is the record of which model the agent was asked to run on.


5. **Run the gate in code:** `forge validate --seal`, as PHASE R4 describes. Fix every failure it lists and run it again until it prints `ok` true. That line is the result; your own check is not. On a pass, `--seal` writes a `sealed_by:` line into the spec's frontmatter: a hash of the spec as validated, which trowel checks before it builds. **Do not edit `spec.md` after this step**; any edit breaks the seal, and the fix is to run this step again.
6. Write the JSON spec (format in the setup script's prompt). For a MIGRATION, include `source_inventory` and `destination_naming_rule` in both the spec and the JSON.
7. Write the progress file with one line per user story marked [PENDING].
8. Delete the state file.
9. Do NOT delete `transcript.md` — it remains the working artifact, and `/forge:resume` needs it.
9.4. **Write the run's report.** Run `forge report`. It writes `{SESSION_DIR}/report.md` from what the commands recorded: where the time went by phase, how many questions were asked and how many came after the spec was written, what the reviewer found in each round, and how many earlier answers were replaced. Show the user its `summary` in one line and the path.
9.5. **Write the build handoff.** Run `forge handoff`. It prints the handoff as `text` and writes `{SESSION_DIR}/handoff.md`. It works out the `/trowel:build` and `/foundry:start` commands for this spec, with their flags, from the spec's size and from the earlier trowel and foundry runs in this repository, so the user can paste one into a new session. Show `text` to the user as the last thing before the promise, command blocks unchanged. You may correct a flag only from something the user said in this interview (the URL the app runs at, a cap they asked for), and say which answer it came from; add nothing else.
10. Output `<promise>SPEC FORGED</promise>`. It is unreachable until R3.5 has passed and `forge validate` has printed `ok` true.
11. STOP. The handoff is the only next step you give: do not offer to implement, start a build, change code or run further commands. The spec is the deliverable; a builder builds it.

## REQUIREMENT CLASSIFICATION

Every requirement is Locked, Flexible or Informational; the PHASE R3 template and its verbatim-fidelity rules say how each is written. To sort them:

- The user said "must", "exactly", "require" → **Locked**: the user's words, or the description of the option they picked, in quotes with `[from A-NNN]`. If you cannot find a quote that states the decision, it is not Locked: make it Flexible or ask again. Never invent a quote.
- The user described the behaviour they want and left the approach open → **Flexible**.
- The user gave background → **Informational**. Every R1.5 research finding that is not a requirement also goes here, so the builder sees it.

A builder implements Locked exactly, uses judgement on Flexible, and reads Informational as context.

---

## BROWNFIELD (flow delta on)

Applies only when the R-pre run plan switched the flow delta on, which happens only when the user passed `--brownfield` or asked for it. **Before R0, read `${CLAUDE_PLUGIN_ROOT}/references/brownfield.md` in full and follow it**: it replaces R0 (flow-map) and R2 (hop-by-hop interview) and adds to R3 and R4. Do not read it on any other run.

One piece of that pipeline stays here, because forge's `model` option is substituted only in this file: the model for the `flow-mapper` spawn in its R0 step 1.


   **Model for this spawn — forge's `model` user config option.** `flow-mapper` ships in foundry, but forge is what spawns it, so the value that reaches it is **forge's** `model` option — the one set under `forge@guild`, not the identically-named option under `foundry@guild`. The configured value is substituted between the arrows on the line below. This is a second, independent substitution of that option, so resolve it here on its own rather than carrying a decision over from FINALIZATION SEQUENCE step 4.5. Read what is actually sitting between the arrows, then follow whichever of the three cases matches. The arrows are delimiters only and are never part of the value.

   → ${user_config.model} ←

   - **Nothing between the arrows** — or an unsubstituted `${...}` placeholder still sitting between them, meaning the option is not declared in this installed build: the option is unconfigured. Spawn `flow-mapper` with **no `model` parameter at all**. Never pass `model=""`; an unset option substitutes as an empty string, and an empty string at a spawn is a malformed spawn rather than a no-op. The agent's own frontmatter pin governs — or, on the inline-content fallback (the flow-mapper file passed as the prompt, see the reference file's R0 step 1), the inherited session model — and behavior is byte-identical to a build that never had this option.
   - **Exactly one of `opus`, `sonnet`, `haiku`, `fable`, `inherit`:** pass that value as the `model` parameter on this Agent spawn. This spawn and the `forge:spec-reviewer` spawn at R3.5 (FINALIZATION SEQUENCE step 4.5) are the only two spawns in this command that take their model from the option. No other spawn does — `forge:researcher` (R1.5) keeps its own frontmatter pin, and this main thread keeps inheriting the session model. V3 brownfield does not run the four V2 `Explore` surveyors at all, and in V2 they keep inheriting the session model too.
   - **Anything else:** refuse. Do not spawn, and do not guess at a nearest match. Report to the user:

     `forge model option: "<value>" is not an accepted value. Accepted values are: opus, sonnet, haiku, fable, inherit.`

     R0 does not run until the option is corrected or cleared. Without a flow graph there is nothing for R2 FLOW-INTERVIEW to confirm hops against, so the V3 pipeline cannot start and `<promise>SPEC FORGED</promise>` stays unreachable.

   Naming a model the consumer cannot reach does not break the spawn: Claude Code runs the subagent on the newest permitted version of that family, or on the inherited model when the allowlist permits none, and warns — R0 still runs either way.

   **Record the spawn.** Before spawning, state the resolved outcome in your response — `spawning flow-mapper with model=<value>` when you are passing one, or `spawning flow-mapper with no model parameter (option unset)` when you are not. Forge ships no MCP server and so writes no spawn log; this line is the record of which model the agent was asked to run on.
