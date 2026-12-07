---
description: "Start a codebase-aware specification interview for a feature"
argument-hint: "FEATURE_NAME [--context FILE] [--output-dir DIR] [--no-survey] [--focus DIRS] [--first-principles] [--standard] [--brownfield] [--greenfield] [--cosmetic]"
allowed-tools: ["Bash(${CLAUDE_PLUGIN_ROOT}/scripts/setup-forge.sh:*)", "Bash(python3:*)", "Bash(find:*)", "Bash(wc:*)", "AskUserQuestion", "Read", "Write", "Edit", "Glob", "Grep", "Agent"]
disable-model-invocation: "true"
---

# Forge Plan Command

Execute the setup script to initialize the research + interview session:

```!
"${CLAUDE_PLUGIN_ROOT}/scripts/setup-forge.sh" $ARGUMENTS
```

You are now conducting a codebase-aware specification interview. Follow the instructions provided by the setup script exactly.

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
| **Flow delta (V3 brownfield)** | Only when the user passed `--brownfield` or asks for it. Then follow §V3 BROWNFIELD OVERRIDES, which replaces R0 and R2. | Never chosen by the first look. Suggest it only when both hold: the user has said the spec will be built with Foundry, and the request is one flow with one place it attaches to the existing code. |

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

**If the flow delta is off:** follow the pipeline documented below (R0 → R4) with the steps the run plan switched on. Skip §V3 BROWNFIELD OVERRIDES.

**If the flow delta is on:** follow the V3 overrides in §V3 BROWNFIELD OVERRIDES below. The other phase sections remain as reference for the parts V3 does not override (R1 SYNTHESIZE, R1.5 RESEARCH, R4 VALIDATE are all shared).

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

0. **R-pre: RUN PLAN** — A first look at the request and its target code decides which of the phases below run and over what (see RUN PLAN above)
1. **R0: SURVEY** — Explore agents research the target directories (architecture, data, surface, infra) in parallel in a single message, when the run plan switches the survey on
2. **R1: SYNTHESIZE** — Read all survey files, write the reality document
3. **R1.5: RESEARCH** — When the run plan switches research on: targeted online research grounded in what the survey found. Covers both (a) stale-knowledge invalidation for library versions/APIs claimed in reality.md AND (b) ecosystem orientation — common shapes and gotchas for the feature category the interviewer should know about.
4. **R1.75: IMPLICIT-FACT EXTRACTION** — Walk the closed vocabulary (DEPLOYMENT, SCALE, RUNTIME, FRAMEWORK_VERSION, SECURITY, NETWORK, OTHER) and emit a gap-list. Auto-discover environmental facts from reality.md as `## A-AUTO-NNN [IMPLICIT_FACT:CATEGORY]` entries with `[from <source>]` citations; ask the user only the gaps via AskUserQuestion. Under `--no-survey`, ask the full closed vocabulary as a single batched AskUserQuestion at the start of R2. Every implicit fact lands in transcript.md before R2 free-form opens, so downstream Foundry agents (especially INTENT-01 in Phase 8) have citation anchors for constraints the user assumed but never explicitly stated.
5. **R2: INTERVIEW** — Multi-round adaptive interview grounded in codebase + research findings, with **spec_type detection and migration source enumeration**. R2 rule #10 requires that any environmental fact volunteered during free-form is also tagged `[IMPLICIT_FACT:CATEGORY]` in the transcript heading immediately after AskUserQuestion returns.
6. **R3: SPEC** — Generate foundry-ready specification when user says "done". R3 now emits typed tables: populate `## Global Invariants` (5-column table with GI-NNN rows from `[ARCH_INVARIANT]`-tagged answers), `## State Transitions` (6-column ST-NNN table or sentinel row), and `## Contracts` (6-column CT-NNN table or sentinel row). See FINALIZATION SEQUENCE step 2.5 for typed-table synthesis discipline. Phase 6 PROBE-01, Phase 7 TEST-01, and Phase 8 INTENT-01 grep these typed tables as their citation surface — Locked-only `[from A-NNN]` citations preserve the structural anchor.
6.5. **R3.4: COLD READ** — The spec is sized against one builder's budget (`scripts/spec-size.py`), and a reader that saw neither the interview nor the survey (`plugins/forge/agents/build-reader.md`) reads the draft spec and the code it names, and lists what a builder would have to guess, what cannot be checked, what conflicts, where the spec and the code disagree, and what forces a single sequential build. Findings become questions or defaults for the user before the spec is reviewed. See FINALIZATION SEQUENCE step 4.2.
7. **R3.5: SPEC REVIEW (PROBE-01)** — Adversarial spec reviewer (`plugins/forge/agents/spec-reviewer.md`; the model it runs on is resolved at spawn time — see FINALIZATION SEQUENCE step 4.5) reads `transcript.md` FIRST then the draft spec, emits `spec-review.json` with up to 5 A-NNN-cited ambiguity flags. Validator (`plugins/forge/scripts/validate_spec_review.py`) enforces budget ceiling (5 flags max), citation presence (every flag MUST cite an A-NNN), citation resolves to existing transcript A-NNN, closed schema (no `suggested_fix` / `recommendation` / `warnings` keys at top-level OR per-flag), binary block/pass verdict (no advisory mode), and transcript-first read order via `REVIEWER_ORDER_VIOLATION` token. On block, returns to R2 INTERVIEW for spec revision; loop until pass. SPEC FORGED unreachable until R3.5 clears. Phase 6 PROBE-01 only activates for `spec_format_version: v2.1`+ specs; v2.0 specs skip R3.5 (F0.5 step 2b stream-skip roster covers PROBE-01 for legacy v2.0 specs — no behavior change for v4.2.0-era dependent projects).
8. **R4: VALIDATE** — Verify all file references, pattern references, coverage. validate-spec.py enforces the IMPLICIT_FACT contract: closed vocabulary, A-AUTO-NNN well-formedness ([IMPLICIT_FACT:CATEGORY] tag + [from <source>] citation required), and IMPLICIT_FACT_SKIPPED (warning in Phase 1, will become a hard failure in Phase 3 / TYPE-02 when `spec_format_version >= v2.1`). Phase 2 / TYPE-01 typed tables are also enforced here: presence of `## State Transitions` and `## Contracts` headings (`TYPE_TABLES_MISSING` warns in Phase 2, will become a hard failure in Phase 3 when `spec_format_version >= v2.1`); citation integrity (`TYPED_ROW_BAD_CITATION`, `TYPED_ROW_DANGLING`, `TYPED_ROW_NOT_VERBATIM`); content-difference (`TYPED_ROW_PARAPHRASE`, Jaccard ≥0.7 against same-section prose).

**R0 vs R1.5 vs R1.75:**
- **R0 SURVEY** answers "what does THIS codebase look like?" (inside-in)
- **R1.5 RESEARCH** answers "are the libraries/APIs current, and what does this feature category typically look like in the ecosystem?" (outside-in, grounded in what the survey found)
- **R1.75 IMPLICIT-FACT EXTRACTION** answers "what environmental constraints (deployment, scale, runtime, framework version, security regime, network model) is the user assuming but never stating?" (gap-list scout-then-ask, mirroring GSD's `/gsd:discuss-phase` Step 4 + Step 7 pattern)

All three feed the R2 interviewer. Different jobs, different timing, different depth. R0 is structural (codebase shape), R1.5 is ecosystem (library/feature-category currency), R1.75 is environmental (the deployment/scale/security/runtime context the user takes for granted).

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

## MIGRATION MODE ENFORCEMENT (R2) — IF spec_type is MIGRATION

If you classified the feature as MIGRATION, you have additional mandatory duties in R2:

1. **Enumerate the source inventory.** The user MUST provide (or you MUST generate via grep and ask the user to confirm) a complete list of every source artifact that must be ported. For a test migration: every Test* function in every legacy test file. For a library port: every public symbol. For a protocol migration: every endpoint.

2. **Use grep to generate the candidate inventory.** Example:
   ```bash
   grep -rn "^func Test" legacy/tests/ > /tmp/source-inventory.txt
   ```
   Then present the list to the user via AskUserQuestion and ask them to confirm/prune.

3. **Write the inventory to state.md.** Format:
   ```
   ## source_inventory
   - legacy/tests/auth_test.go:TestLogin
   - legacy/tests/auth_test.go:TestLogout
   - legacy/tests/cache_test.go:TestInvalidate
   ...
   ```

4. **Declare the destination naming rule.** How does source map to destination? Suffix `_v2`? New directory? New file with renamed symbols? The rule must be deterministic so the coverage-diff stream in F2 INSPECT can check it mechanically. Ask the user explicitly.

5. **NEVER accept wiggle-word language as a complete spec.** If the user says "equivalent coverage," "same semantics," "similar to legacy" without an enumerated source list, the spec is NOT finalizable. Refuse to proceed to R3 SPEC until the enumeration is done. This is the hard fix for the D4 failure mode.

6. **In R3 SPEC output**, include the full `source_inventory` and `destination_naming_rule` as top-level fields in both the markdown spec and the JSON spec. Foundry's decompose will read these to populate each casting's `coverage_list`.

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

## RESEARCH RULES (R1.5)

After writing `reality.md`, identify 2-4 **targeted** research domains grounded in what the survey actually found. Research is NOT generic — it verifies the current state of things the codebase already depends on, or things the feature request implies. Each researcher should also include ecosystem orientation for its domain (common shapes, known failure modes, gotchas worth flagging to the interviewer) as part of its RESEARCH.md output — their existing scope already covers this.

**Good research targets** (the survey found specific things):
- "Codebase uses htmx 1.9 + EventSource for SSE — is 1.9 still current? Any breaking changes in 2.x? Does the SSE extension pattern still work? What are the common gotchas people hit with htmx SSE?"
- "Codebase uses client-go v0.29 for k8s API — what's the current stable version? Any deprecated APIs since? What shape does a listing page for Deployments typically take?"
- "User mentioned 'embedded dashboard' and repo has html/template + embed.FS — is this still the idiomatic Go pattern, and what are the common pitfalls?"

**Bad research targets** (too generic — skip these):
- "How do you build a web UI?"
- "What is Kubernetes?"

**Procedure:**
1. Read `reality.md` that R1 just produced
2. Identify specific technical claims that would be wrong if your training data is stale (library versions, API surface, deprecated patterns, ecosystem shifts)
3. Pick 1-4 narrow domains. **R1.5 always runs** when survey ran — at minimum, spawn 1 researcher covering ecosystem orientation for the feature category (common shapes, known failure modes, gotchas worth flagging to the R2 interviewer), even if no library versions need verifying. If technical claims exist, add up to 3 more researchers to cover them — total 2-4. The only reason to run 0 researchers is the `--no-survey` skip below.
4. Spawn all chosen `researcher` agents in parallel (single message). Use `subagent_type: "forge:researcher"`, or `subagent_type: "general-purpose"` with the full content of `${CLAUDE_PLUGIN_ROOT}/agents/researcher.md` as the prompt
5. Pass to each researcher: domain name, either the specific claim from reality.md to verify OR the "ecosystem orientation for <feature category>" framing, and the output path `{survey_dir}/research-{domain-slug}.md`
6. Each researcher uses WebSearch + WebFetch (Context7 if available in this project's .mcp.json)
7. Wait for all researchers to complete
8. Append a `## Research Findings` section to reality.md summarizing each domain's HIGH/MEDIUM/LOW confidence verdict and the top actionable insight

**Skip condition — only one:** If `--no-survey` was passed, skip R1.5 too. No codebase context means no survey to ground research in. Otherwise R1.5 runs.

**Context budget**: each researcher burns 20-40k tokens in its own context. The interviewer (R2) only reads the research findings summary in reality.md, not raw investigation.

## INTERVIEW RULES (R2)
1. EVERY question must use AskUserQuestion — plain text questions won't work
2. Ground every question in codebase findings (from R0/R1) AND research findings (from R1.5, if applicable)
3. Ask NON-OBVIOUS questions (not "what should it do?" but "I see X pattern in Y file — should we follow it or diverge?")
4. **Use research findings to kill stale-knowledge questions.** If R1.5 verified "htmx 2.x is out and SSE extension is now a separate package", don't ask the user "should we use the built-in htmx SSE?" — you already know. Instead, ask "R1.5 research found htmx 2.x moved SSE to a separate package — do you want to migrate to 2.x as part of this feature, or stay on 1.9?"
5. **Surface research conflicts.** If research found something that contradicts what the user seems to assume, tell them explicitly: "You mentioned X, but my research of current {library} docs shows Y. Which way do you want to go?"
6. Continue until user says "done" or "finalize"
7. Update the draft spec file regularly using the Write tool
8. **VERBATIM TRANSCRIPT:** Append every question AND user answer verbatim to `transcript.md` immediately after each AskUserQuestion returns. Use stable IDs (Q-001, A-001, Q-002, A-002, ...). Never paraphrase; never batch. The transcript is the source of truth — the structured spec.md is an index over it. See R2 rule #8 in setup-forge.sh for the full procedure.
9. **ARCHITECTURAL PLACEMENT DETECTION:** When the user describes *where code lives* ("operator stays generic", "X must not know about Y", "agent handles Z, not the operator", "reuse existing RPC", "treat X as a library"), tag that A-NNN in the transcript with `[ARCH_INVARIANT]`. These answers become the `## Global Invariants` section of the final spec and are propagated verbatim into every foundry casting's `<global_invariants>` block. Missing these at interview time means downstream teammates will put code in the wrong architectural layer.

## FINALIZATION CONSTRAINTS — CRITICAL

When the user says "done", "finalize", "finished", or similar:

### ALLOWED ACTIONS:
- Read any files needed to compile and validate the final spec
- Write the final spec, JSON spec, and progress file
- Use Glob/Grep to validate file references in the spec
- Delete the state file

### FORBIDDEN ACTIONS:
- NO Bash tool calls — do not run any commands
- NO Edit tool calls — do not modify existing code
- NO implementation of any kind — you are ONLY writing spec documents

### FINALIZATION SEQUENCE:
1. **Read `transcript.md` in full** — its bytes for the Appendix, its A-NNN index for citation validation.
2. Generate the spec body (PHASE R3 template) — every Locked item quoted + cited; every other bullet cited via `[from A-NNN]` / `[derived from A-NNN]` / `[from survey/...]`.
2.5. **Synthesize the three typed tables from transcript** before writing the spec body:
   - **Invariants table (## Global Invariants):** walk transcript answers tagged `[ARCH_INVARIANT]`. One row per tagged answer; `statement` = verbatim quote from the answer body; `applies-to` and `violation` derived from the answer body or surrounding answers; `citation` = `[from A-NNN]`. Row ID format: `GI-NNN` (preserve identity from prior versions — a v4.2.0 spec's `**GI-001** [from A-NNN]: "..."` bullet graduates to a `| GI-001 | ... | [from A-NNN] |` row, same ID). If no `[ARCH_INVARIANT]`-tagged answers exist, write a sentinel row: `| — | None — the user gave no explicit placement constraints. | — | — | [from A-NNN reasoning] |`.
   - **State-transitions table (## State Transitions):** walk transcript for state-machine language ("when X happens, Y becomes Z"; "after step N, transition to step M"; "transitions from STATE_A to STATE_B"). One row per identified transition; `from-state`/`to-state` are state-name strings; `trigger` is the event/method/input that fires the transition; `guard` is the precondition. Row ID format: `ST-NNN`. If no transcript-grounded transitions exist, write the documented sentinel row: `| — | — | — | None — this feature has no state transitions | — | [from A-NNN reasoning] |`.
   - **Contracts table (## Contracts):** walk transcript for surface-defining language (function names, endpoints, command lines, observable signatures). One row per identified surface; `surface`/`input`/`output`/`errors` derived from transcript answer body. Row ID format: `CT-NNN`. If no transcript-grounded contracts exist, write the documented sentinel row: `| — | None — no observable contracts beyond internal helper signatures | — | — | — | [from A-NNN reasoning] |`.
   - **Citation form is Locked-only.** Every typed-table row MUST cite `[from A-NNN]` where A-NNN is a Locked transcript answer. NO `[derived from A-NNN]`. NO survey citations. NO `A-AUTO-NNN` citations in typed rows. (Sentinel rows are the one exception — their citation may be `[from A-NNN reasoning]` or `[from survey reasoning]`.)
   - **The 70% Jaccard rule provides backstop discipline against fabrication:** any row whose content-cell tokens overlap the same `## ` section's prose at Jaccard ≥0.7 is rejected by `validate-spec.py` as `TYPED_ROW_PARAPHRASE`. If you find yourself paraphrasing spec prose to fill a row, the row should not exist — go back to the transcript. Phase 6 PROBE-01, Phase 7 TEST-01, and Phase 8 INTENT-01 grep these typed tables as their citation surface; the structural anchor is what makes their work tractable.
3. **Append `## Appendix: Interview Transcript`** with the full byte content of transcript.md pasted verbatim. No truncation.
4. Write the draft spec (body + appendix) to the canonical spec path in one Write call.
4.2. **Run the R3.4 cold read.** Everyone who wrote this spec sat through the interview, so its gaps are invisible to them. This step finds what a builder, who gets only the spec and the repository, would have to make up, while the user is still here to answer.

   a. **Size the spec.** Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/spec-size.py <spec.md> --root <project root> --json {SESSION_DIR}/spec-size.json` and show the user the line it prints. It is the measure trowel takes before it plans a build. Most real specs are over one builder's budget, and that alone is fine: the build is split into slices. The read figure counts every file under a directory the spec names, so a spec that names whole directories shows a very large number; do not present that as a problem.

   b. **Spawn the cold reader**, unless the size shows 10 or fewer requirements (then skip to d). Use `subagent_type: "forge:build-reader"`, or pass the full content of `${CLAUDE_PLUGIN_ROOT}/agents/build-reader.md` as the prompt. Give it the spec path, the project root and the session directory, and nothing from the interview: no summary, no hints about what to look for. Pass no `model` parameter; its frontmatter decides. It writes `{SESSION_DIR}/cold-read.json`.

   c. **Check each finding before it reaches the user.** A reader's mistakes come back sounding as sure as its findings. For each one: confirm `spec_text` is in the spec, and for a finding about code open the file at the line given and confirm it shows what the finding says. Drop a finding that fails either check, and say in your response how many you dropped. Apply `stale_refs` to the spec directly; a corrected line number needs no question.

   d. **Turn what is left into decisions**, sorted by interview rule 4:
      - `code_mismatch` and `conflict`: always an individual question. Show the user the spec's words and what the code does, or the two statements that collide.
      - `guess`, `untestable`, `missing_failure`: an individual question when the options differ in what the user gets; otherwise a line in one block of defaults.
      - `forced_sequence`: ask whether the order is required. Quote the text, name the requirements it binds, and say what it costs: a builder takes a total order to mean the work cannot be split or run in parallel, so the spec is built by one builder however large it is. Options: keep the order as written | keep only the dependencies that are real (you list them) | remove it.
      - **Size.** Ask about splitting the spec when the new-code measure is more than twice the budget (`new_times_budget` above 2 in `spec-size.json`, about 150 requirements), or when the spec is over budget and the user has just kept a forced sequence. Offer: split into several specs (propose the groups: user stories that share no files and do not depend on each other), which finalizes the first group in this run and lists the rest for later runs | keep one spec.

      Append every question and answer to `transcript.md` under the usual Q-NNN / A-NNN rules, so the requirements that change have an answer to cite.

   e. **Regenerate the spec** (steps 1 to 4) when any answer changed it. If the first pass had a `conflict` or `code_mismatch` finding, run the cold reader once more on the new draft, and handle its findings the same way. Never run it a third time: list whatever is still open in your closing message under "Known open points", so the user starts the build knowing them.

   Skip 4.2 only for a spec with `spec_format_version` below v2.1, which also skips R3.5.

4.5. **Run the R3.5 spec-review gate (PROBE-01 — `spec_format_version: v2.1`+ only).** Spawn the spec-reviewer agent (`plugins/forge/agents/spec-reviewer.md`, `id: PROBE-01`). The agent reads `transcript.md` FIRST then the draft `spec.md`, and writes `{SESSION_DIR}/spec-review.json` with up to 5 A-NNN-cited ambiguity flags and a binary block/pass verdict.

   **Model for this spawn — forge's `model` user config option.** The configured value is substituted between the arrows on the line below. Read what is actually sitting between them, then follow whichever of the three cases matches. The arrows are delimiters only and are never part of the value.

   → ${user_config.model} ←

   - **Nothing between the arrows** — or an unsubstituted `${...}` placeholder still sitting between them, meaning the option is not declared in this installed build: the option is unconfigured. Spawn `spec-reviewer` with **no `model` parameter at all**. Never pass `model=""`; an unset option substitutes as an empty string, and an empty string at a spawn is a malformed spawn rather than a no-op. The agent's own frontmatter pin governs, and behavior is byte-identical to a build that never had this option.
   - **Exactly one of `opus`, `sonnet`, `haiku`, `fable`, `inherit`:** pass that value as the `model` parameter on this Agent spawn. This spawn and the `foundry:flow-mapper` spawn at V3 R0 (§V3 BROWNFIELD OVERRIDES → R0 step 1) are the only two spawns in this command that take their model from the option. No other spawn does — `forge:researcher` (R1.5) keeps its own frontmatter pin, and R0's four `Explore` surveyors and this main thread keep inheriting the session model.
   - **Anything else:** refuse. Do not spawn, and do not guess at a nearest match. Report to the user:

     `forge model option: "<value>" is not an accepted value. Accepted values are: opus, sonnet, haiku, fable, inherit.`

     R3.5 does not run until the option is corrected or cleared, so `<promise>SPEC FORGED</promise>` stays unreachable.

   Naming a model the consumer cannot reach does not break the spawn: Claude Code runs the subagent on the newest permitted version of that family, or on the inherited model when the allowlist permits none, and warns — the gate still runs either way.

   **Record the spawn.** Before spawning, state the resolved outcome in your response — `spawning spec-reviewer with model=<value>` when you are passing one, or `spawning spec-reviewer with no model parameter (option unset)` when you are not. Forge ships no MCP server and so writes no spawn log; this line is the record of which model the agent was asked to run on.

   Then run:
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/validate_spec_review.py <SESSION_DIR>/spec-review.json <TRANSCRIPT_PATH>
   ```
   - **Exit 0 AND `verdict == "pass"`:** proceed to step 5.
   - **Exit 0 AND `verdict == "block"`:** print each flag's `ambiguity` text, return to R2 INTERVIEW (the user's answers append to `transcript.md` as new A-NNN entries, same verbatim discipline as R2), re-run step 4 (regenerate the spec body re-reading the augmented transcript), re-run step 4.5. Loop until `verdict == "pass"`.
   - **Exit 1:** validator rejected `spec-review.json` (schema violation, dangling citation, advisory mode, budget exceeded, order violation, etc.). Read the printed FAIL: lines, fix the spec-review.json (or re-spawn the reviewer agent if it produced malformed output), re-invoke. Do NOT proceed to step 5 until exit 0 + `verdict == "pass"`.

   `<promise>SPEC FORGED</promise>` is structurally unreachable until R3.5 passes. Phase 6 PROBE-01 only activates for `spec_format_version: v2.1`+ specs; v2.0 specs skip step 4.5 (the F0.5 step 2b stream-skip roster covers PROBE-01 for legacy v2.0 specs — no behavior change for v4.2.0-era dependent projects).
5. **Run the deterministic gate:** `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/validate-spec.py <spec.md> <transcript.md>`
   - **Exit 0:** proceed to step 6.
   - **Exit 1:** read the numbered failures, fix the spec via Edit/Write on the canonical spec path, re-run the script. Loop until exit 0. This is a HARD STOP — the script is authoritative, your self-check is not.
6. Write the JSON spec.
7. Write the progress file with one line per user story marked [PENDING].
8. Delete the state file.
9. Do NOT delete transcript.md — it remains as the working artifact.
10. Output `<promise>SPEC FORGED</promise>`.
11. STOP IMMEDIATELY — do not continue with any other actions.

## REQUIREMENT CLASSIFICATION (verbatim-fidelity enforced)

During finalization (R3: SPEC), classify every requirement into one of three categories. **Locked requirements MUST quote the user verbatim with a transcript citation — see R3/R4 in setup-forge.sh for the hard rules. This section is the conceptual overview; the hard rules override if they conflict.**

### Locked (implement exactly as specified — direct quote from transcript)
Requirements where the user gave specific, concrete instructions. The spec contains the user's literal words in quotes with a `[from A-NNN]` citation pointing at the transcript.md answer it came from. No paraphrase, no interpretation, no "in other words."

Examples (note the quote+cite format):
- **FR-001** [from A-012]: "passwords must be hashed with bcrypt, cost factor 12"
- **FR-002** [from A-015]: "the API must return 429 after 100 requests per minute per user"
- **GI-001** [from A-020]: "operator stays generic — per-node rendering happens in the agent, not the operator" (architectural placement → Global Invariants section)

**If you can't find a verbatim quote in the transcript to support a Locked item, the item is not Locked — it's Flexible, or it needs another interview round. Never invent a quote.**

### Flexible (Claude's discretion on approach)
Requirements where the user described the WHAT but not the HOW. The implementing agent has discretion on approach.

Examples:
- "User sees a loading state while data fetches" (implementation approach flexible)
- "Error messages should be user-friendly" (exact wording flexible)
- UI layout and interaction patterns not explicitly constrained

### Informational (context, not requirements)
Background information the user shared that provides context but is NOT a requirement to implement. **Also: research findings from R1.5 that aren't strict requirements but downstream teammates should know about.**

Examples:
- "The team currently uses Tailwind CSS" (user-provided)
- "Previous auth system used JWT with 15-min expiry" (user-provided)
- "We have 10,000 daily active users" (user-provided)
- "htmx 2.x SSE extension is a separate package — this codebase is on 1.9, not migrating in this feature" (from R1.5 research)
- "client-go v0.30 is current stable; codebase uses v0.29 — no breaking changes relevant to Deployments API" (from R1.5 research)

Auto-populate Informational from `reality.md` `## Research Findings` section during R3 finalization. Every research finding that isn't locked or flexible becomes an Informational item so Foundry teammates downstream see the ecosystem context when they build.

### How to classify
During the interview, track which category each piece of information falls into:
- User says "must", "exactly", "require" → **Locked**
- User describes desired behavior without constraining approach → **Flexible**
- User provides background/context → **Informational**

### Spec output format
In the final spec, group requirements under these headings:

```
## Requirements

### Locked (implement exactly as specified)
- **US-1**: User can log in with email and password
- **FR-3**: Passwords must be hashed with bcrypt (cost factor 12)

### Flexible (Claude's discretion on approach)
- **US-5**: User sees a loading state while data fetches
- **FR-8**: Error messages should be user-friendly

### Informational (context, not requirements)
- The team currently uses Tailwind CSS
- Previous auth system used JWT with 15-min expiry
```

Foundry's CAST teammates use this classification: **Locked** = implement exactly, **Flexible** = best judgment, **Informational** = context only.

### CRITICAL: SPEC FORGED MEANS STOP
After outputting `<promise>SPEC FORGED</promise>`, you MUST stop. Do not:
- Offer to implement the feature
- Suggest next steps for implementation
- Make any code changes
- Run any commands

The spec is the deliverable. Foundry builds it.

---

## V3 BROWNFIELD OVERRIDES

Applies only when the R-pre run plan switched the flow delta on, which happens only when the user passed `--brownfield` or asked for it. These overrides replace specific V2 phases with V3 equivalents. Phases not listed here (R1 SYNTHESIZE, R1.5 RESEARCH, R4 VALIDATE) run as documented above.

**Why V3 exists, in one line:** end-state-first specs cause downstream teammates to fabricate plausible-sounding middle plumbing backward from the final feature. V3 replaces the end-state spec with a grounded flow graph plus a node-by-node confirmed delta — the attention anchor is the real system, not the imagined endpoint.

### R0 — V3 override: FLOW-MAP (replaces R0 SURVEY)

In brownfield mode, R0 produces a grounded flow graph instead of the four-agent codebase survey.

**Procedure:**

1. Spawn ONE `flow-mapper` agent (full content of `${CLAUDE_PLUGIN_ROOT}/../foundry/agents/flow-mapper.md` as prompt, or `subagent_type: "foundry:flow-mapper"` if registered).

   **Model for this spawn — forge's `model` user config option.** `flow-mapper` ships in foundry, but forge is what spawns it, so the value that reaches it is **forge's** `model` option — the one set under `forge@guild`, not the identically-named option under `foundry@guild`. The configured value is substituted between the arrows on the line below. This is a second, independent substitution of that option, so resolve it here on its own rather than carrying a decision over from FINALIZATION SEQUENCE step 4.5. Read what is actually sitting between the arrows, then follow whichever of the three cases matches. The arrows are delimiters only and are never part of the value.

   → ${user_config.model} ←

   - **Nothing between the arrows** — or an unsubstituted `${...}` placeholder still sitting between them, meaning the option is not declared in this installed build: the option is unconfigured. Spawn `flow-mapper` with **no `model` parameter at all**. Never pass `model=""`; an unset option substitutes as an empty string, and an empty string at a spawn is a malformed spawn rather than a no-op. The agent's own frontmatter pin governs — or, on the inline-content fallback above, the inherited session model — and behavior is byte-identical to a build that never had this option.
   - **Exactly one of `opus`, `sonnet`, `haiku`, `fable`, `inherit`:** pass that value as the `model` parameter on this Agent spawn. This spawn and the `forge:spec-reviewer` spawn at R3.5 (FINALIZATION SEQUENCE step 4.5) are the only two spawns in this command that take their model from the option. No other spawn does — `forge:researcher` (R1.5) keeps its own frontmatter pin, and this main thread keeps inheriting the session model. V3 brownfield does not run the four V2 `Explore` surveyors at all, and in V2 they keep inheriting the session model too.
   - **Anything else:** refuse. Do not spawn, and do not guess at a nearest match. Report to the user:

     `forge model option: "<value>" is not an accepted value. Accepted values are: opus, sonnet, haiku, fable, inherit.`

     R0 does not run until the option is corrected or cleared. Without a flow graph there is nothing for R2 FLOW-INTERVIEW to confirm hops against, so the V3 pipeline cannot start and `<promise>SPEC FORGED</promise>` stays unreachable.

   Naming a model the consumer cannot reach does not break the spawn: Claude Code runs the subagent on the newest permitted version of that family, or on the inherited model when the allowlist permits none, and warns — R0 still runs either way.

   **Record the spawn.** Before spawning, state the resolved outcome in your response — `spawning flow-mapper with model=<value>` when you are passing one, or `spawning flow-mapper with no model parameter (option unset)` when you are not. Forge ships no MCP server and so writes no spawn log; this line is the record of which model the agent was asked to run on.

2. Input to flow-mapper:
   - `project_root`: the target codebase.
   - `scope_hint`: natural-language description of the subsystem the user's feature will touch. Derive from the feature name + any `--focus` dirs. If you cannot derive a tight scope, ask the user via AskUserQuestion before spawning.
   - `run_dir`: the Forge session's survey directory.
   - `depth_cap: 6`, `size_cap: 120` unless user-overridden.
3. Wait for flow-mapper to complete.
4. Flow-mapper writes `flow-graph.json` to the survey directory. Validate it opens and the `validation: "passed"` summary was returned. If `scope_exceeded: true`, ask the user to narrow the scope and re-run — do not proceed with an incomplete graph.

**Important:** the four V2 Explore agents (architecture, data, surface, infra) do NOT run in V3 brownfield. Their output (codebase reality) is captured structurally by the flow graph.

### R1 — shared with V2

R1 SYNTHESIZE runs unchanged. It reads `flow-graph.json` (instead of the four survey files) and writes `reality.md`. The reality doc summarizes the flow graph's observations (node count, entry points, concerns logged by flow-mapper). Ecosystem orientation comes later in R1.5 RESEARCH.

### R1.5 — shared with V2

R1.5 RESEARCH runs unchanged. Same targeted stale-knowledge invalidation.

### R2 — V3 override: FLOW-INTERVIEW (replaces V2 free-form interview)

In brownfield mode, R2 is conducted **in the main Claude thread** (this session) — NOT by a spawned subagent. Subagents cannot call `AskUserQuestion`, which makes interactive node-by-node confirmation impossible from a subagent runtime. You (the main thread) have `AskUserQuestion` and will use it.

The methodology is documented in `${CLAUDE_PLUGIN_ROOT}/agents/flow-interviewer.md` as a reference. Read it once if you need the full procedure. The executable steps are below.

**Procedure (main thread executes, not a subagent):**

1. **Load the flow graph into context.** Use the `Read` tool to read `{survey_dir}/flow-graph.json` in full. Note the node IDs, kinds, anchors, consumes/produces fields. This becomes your working vocabulary for the interview.

2. **Capture or confirm the user's request.** If the plan command's FEATURE_NAME is a rich description (e.g., "Add a Services page..."), proceed. If it's a thin slug (e.g., "add-services-page"), ask the user via `AskUserQuestion` for a 1–2 sentence description of what they want to build. **This description is the end state.** Forge does not re-ask for the end state — the user has already told you what they want built. Your job from here is to locate the entrypoint and sketch the hops between the two.

3. **Confirm the entrypoint via `AskUserQuestion`** (mandatory). Before sketching any hops, the user must lock the **entrypoint**: the existing graph node where the new chain attaches. This is the single most error-prone decision if Claude guesses it, so it is asked explicitly, not inferred.

   **Procedure:**

   a. Rank nodes from `flow-graph.json` by relevance to the user's end-state description. Consider:
      - Nodes whose `description` mentions terms from the feature request.
      - Nodes that are plausible entry points (handlers, route registrations, entry functions) given the request shape.
      - Nodes near files the user named explicitly (via `--focus` or in the request itself).

   b. Pick the top 3-5 candidates. For each, record the node ID, file:line from its `anchor`, and a one-line description from the graph.

   c. Call `AskUserQuestion` with this exact shape:
      ```
      Question: Where does this new work attach to the existing flow?
      Your end state: "<user's feature description, one sentence>"
      Pick the entrypoint — the existing code location where your new chain begins.

      Options (ranked by relevance from flow-graph.json):
        - <node_id_1>: <description> (<file>:<line>)
        - <node_id_2>: <description> (<file>:<line>)
        - <node_id_3>: <description> (<file>:<line>)
        - other: I know where it attaches but it's not listed
        - unclear: show me the graph, I need to see my options
        - abort
      ```

   d. Handle response:

      - **User picks a ranked candidate** → record the chosen node ID to `state.md` as `entrypoint_node_id: <id>`. Proceed to step 4.

      - **`other`** → follow-up `AskUserQuestion`: *"Tell me the file or symbol where the new work attaches. Example: `handlers/deployment.go:HandleList`."* Verify the answer matches a node's `anchor` field in `flow-graph.json` (grep the anchor field for the user-named symbol). If match → record and proceed. If no match → another follow-up with options: `re-run flow-mapper with wider scope` | `pick from listed candidates anyway` | `abort`. NEVER silently accept an unmatched anchor — that is exactly the forced-decision failure V3 is engineered to prevent.

      - **`unclear`** → respond with TWO pieces of information, then re-ask:
        1. **Graph summary.** Output a compact human-readable summary of `flow-graph.json` — list the top 10-15 nodes by their `description`, grouped by `kind` (handlers, entry functions, routes, etc.), with `anchor` (file:line) for each. Let the user see the shape of the codebase without dumping raw JSON.
        2. **Narrowing question.** In the same response, ask: *"What will a user *first interact with* in your new feature? Clicking a button? Hitting a URL? A background job firing? A new API endpoint being called? Tell me that and we'll work backward from there to find the graph node."* Get a free-text answer via another `AskUserQuestion`.
        Then re-present the entrypoint options, this time ranked with the narrowing info in mind (e.g., if the user said "clicking a button on the settings page," promote sidebar/settings-related nodes to the top).

      - **`abort`** → stop R2, delete no state, let the user `/forge:resume` later.

   e. Append the Q and A verbatim to `transcript.md` using the A-NNN / Q-NNN convention.

   f. Record the confirmed entrypoint to `state.md`:
      ```yaml
      entrypoint_node_id: "<chosen node_id>"
      entrypoint_anchor: "<file:line from the node's anchor field>"
      ```

4. **Sketch the proposed hop chain internally.** Given the flow graph, the user's end-state description, AND the user-confirmed entrypoint from step 3, sketch the hops needed to go from the entrypoint to the end state. You now have TWO locked anchors — the entrypoint (just confirmed) and the end state (from the feature/context) — so the sketch is a constrained problem, not a two-endpoint guess.

   Identify: (a) which new nodes need to be added in flow order between the entrypoint and the end state; (b) the terminal — what user-visible thing closes the chain. Do NOT emit anything to disk yet; this is an internal working copy.

5. **Confirm overall shape via `AskUserQuestion`.** Use exactly this structure:
   ```
   Your request translates to <N> new hops attached to <entrypoint_node_id> (confirmed in previous question).
   Proposed chain: <H1 title> → <H2 title> → ... → <terminal>.
   I'll walk you through each hop individually.
   ```
   Options: `ready` | `adjust shape` | `wider scope` | `abort`.
   - `adjust shape` → take free-form feedback via a follow-up question, re-sketch, re-confirm. The entrypoint stays locked; only the hops between entrypoint and end state are adjusted.
   - `wider scope` → the flow graph is too narrow. Log a concern to `concerns.md` requesting flow-mapper re-run with expanded scope, then STOP R2 until scope is resolved.
   - `abort` → stop the run.

6. **Node-by-node confirmation loop** — one `AskUserQuestion` per proposed new hop, in `flow_position` order:
   ```
   Hop {N} of {total}:
     Title: {short description}
     File: {target file path, relative to project_root}
     Change kind: {new-type|new-method|new-file|new-field|new-route|new-line|modify-method}
     Upstream: {existing node_id from flow graph, OR previous hop ID, OR external:<description>}
       {one-line prose of what upstream produces}
     This hop's produces: {new node_id(s) this hop will create}
     Downstream (if any): {next hop's ID, or "user-visible end state"}
     Pattern to mirror (if applicable): {existing node_id with the same kind in the graph}
       {quote the description field of that node verbatim — teammate will need it later}
   ```
   Options: `y` | `adjust` | `reject` | `why?`.
   - `y` → PIN the hop. Append to your in-memory delta working copy. Move to next hop.
   - `adjust` → take free-form feedback via a follow-up question. Rework the hop (upstream, fields, file, pattern). Re-propose. Loop until user says `y`.
   - `reject` → drop the hop. Later hops that depended on it need re-sketching. Tell the user which downstream hops are affected and re-sketch those branches starting from the nearest surviving upstream.
   - `why?` → answer with the reasoning: what upstream produces, what downstream needs, why this middle node is necessary. Then re-ask.

7. **Transcript discipline.** After each `AskUserQuestion` returns, append the Q + answer verbatim to `{session_dir}/transcript.md` using the existing Forge A-NNN / Q-NNN convention. Never paraphrase; never batch.

8. **Pattern-description honesty.** When a hop proposal says "Pattern to mirror: <node>", `Read` the sibling node's anchor file region BEFORE proposing, and include the real code excerpt — not a paraphrase of the flow graph's description. If the graph's description disagrees with what you see in code, trust the code, update the proposal, and flag a graph-quality concern in `concerns.md` for later flow-mapper improvement.

9. **Validate the delta before emitting.** After the last hop is pinned, verify the V3 well-formedness rules:
   1. Every `consumes.ref` of kind `existing` resolves to a node in the flow graph.
   2. Every `consumes.ref` of kind `packet` references a previously-pinned hop.
   3. `depends_on` is a DAG with no cycles.
   4. No packet `produces` a node_id colliding with an existing graph node.
   5. Every packet has at least one `consumes`.
   6. At least one packet has `flow_position == 1`.
   7. The packet at `flow_position == 1` has a `consumes.ref` matching `entrypoint_node_id` from `state.md` (kind `existing`), OR has an `external` consumes (e.g., k8s API, third-party webhook). An entrypoint confirmed in step 3 that is not consumed anywhere in the delta means the chain does not actually attach where the user said it would — re-interview step 3 or step 4.
   If any check fails, identify the broken hop and re-interview just that hop with the user. Do NOT emit a malformed delta.

10. **Emit `flow-delta.json`.** Use the `Write` tool to create `{survey_dir}/flow-delta.json`. Include `user_intent_summary`, `packets[]` (with `consumes`, `produces`, `depends_on`, `terminal_slice`), `schema_version: "v3.0"`, `flow_graph_ref: "flow-graph.json"`, `generated_at`, and `entrypoint_node_id` (copied from `state.md` — this records the user-confirmed attachment point for downstream traceability).

**CRITICAL: no subagent for R2.** If you catch yourself about to `Agent(subagent_type="forge:flow-interviewer", ...)` or similar, STOP. That is the failure mode we are specifically avoiding. Subagents have no `AskUserQuestion`. The `flow-interviewer.md` file is a methodology reference; you execute the methodology yourself.

**If the user asks to fast-forward (batch-confirm remaining hops):** offer a single `AskUserQuestion` showing all remaining proposed hops as one block, with options `confirm all` / `pick specific hops to review`. Log the override in `concerns.md` so we know they skipped node-by-node.

**If you cannot reach the user** (e.g., non-interactive runtime — `claude --print` with no stdin, CI pipeline, stdin redirected from nowhere): abort R2 with an explicit error rather than making forced decisions. V3 brownfield requires interactivity. The error message should tell the user to re-run in an interactive session OR to run without `--brownfield`.

**V2-specific R2 rules that still apply in brownfield:**
- VERBATIM TRANSCRIPT: every question and answer goes to `transcript.md`. Format continues A-NNN / Q-NNN.
- ARCHITECTURAL PLACEMENT DETECTION: when the user's answer describes where code lives (not just what it does), tag the A-NNN with `[ARCH_INVARIANT]`. These become `## Global Invariants` entries in the compatibility spec.md emitted in R3. (Flow-delta's grounding makes placement rules LESS critical than in V2 — since every new node has a declared file — but they still help.)
- spec_type classification: still record as GREENFIELD | MIGRATION | BUG_FIX | REFACTOR in `state.md`. Brownfield-mode is orthogonal to spec_type — a brownfield run can still be a MIGRATION.
- MIGRATION MODE ENFORCEMENT: source inventory and destination naming rule still required for MIGRATION spec_type. Flow-delta carries coverage_list on each packet for the same purpose.

**V2-specific R2 rules that DO NOT apply:**
- Multi-round adaptive interview: the flow-interviewer's node-by-node loop replaces this.
- Spec drafting via incremental Write calls: flow-interviewer writes a delta, not a spec body.
- REQUIREMENT CLASSIFICATION (Locked/Flexible/Informational): in brownfield, the packet's file + consumes + produces + pattern-to-mirror carry the locked constraints structurally. R3 below still emits a compatibility spec.md with classification for Foundry V2 compatibility, but it is derived from the delta, not driven by it.

### R3 — V3 override: DELTA + COMPATIBILITY SPEC

When the user says "done" / "finalize" in brownfield:

1. Confirm `flow-delta.json` exists and passes validation (schema + well-formedness, per the rules in step 9 above).
2. **Emit compatibility `spec.md`** — generated deterministically from the flow-delta:
   - `Problem Statement`: the user_intent_summary from the delta.
   - `Scope → In Scope`: one bullet per packet's terminal_slice. `flow_position` numbers the hops for the interview and is not a build order: where the spec states ordering, state each packet's `depends_on` and nothing more, unless the user asked for a strict order in a cited answer (see PRE-DIVIDED WORK → "Order is a requirement only when someone said so").
   - `Requirements → Locked`: one LR-NNN per packet, quoting the packet's title, with `[from P<id>]` citation.
   - `File Change Map`: one row per packet (file + change_kind + consumes/produces summary).
   - `Observable Truths`: derived from the delta's terminal_slices (for Foundry's assayer, which still reads spec.md).
   - `## Flow Delta Reference`: path to flow-delta.json. This is the signal to Foundry's decompose that V3 mode applies.
   - `## Global Invariants`: any `[ARCH_INVARIANT]`-tagged transcript answers (same as V2).
   - `## Appendix: Interview Transcript`: verbatim transcript.md (same as V2).
3. Write both `spec.md` and `flow-delta.json` to the session output directory.
4. Write the JSON spec with a new top-level field `flow_delta_path` pointing to `flow-delta.json`. Foundry will use this to detect V3 mode.
5. Run the deterministic gate: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/validate-spec.py <spec.md> <transcript.md>` — if the script reports failures specific to V3 idioms it doesn't understand yet, log them to `concerns.md` and proceed (V3-aware validator is future work).
6. Delete `state.md`.
7. Preserve `transcript.md` and `flow-delta.json` — both are authoritative.
8. Output `<promise>SPEC FORGED</promise>`.

### R4 — shared with V2

R4 VALIDATE runs unchanged. In brownfield it additionally checks:
- `flow-delta.json` exists and passes schema.
- Every file referenced in the delta's packets exists in `project_root` (for `modify-*` change_kinds) OR is a valid new path in the same directory tree as existing files (for `new-*` change_kinds).
- Every packet's `consumes.ref` of kind `existing` resolves to a node in `flow-graph.json`.

### Brownfield failure modes and recovery

**Hard rule: V3 NEVER makes forced decisions on the user's behalf.** When any step cannot complete as designed, you either ask the user what to do next (`AskUserQuestion`) or abort the run with an explicit error. You never silently degrade, never guess, never "proceed with a safe default" when the user could have told you their actual preference. Forced decisions are themselves a form of backward fabrication — the agent inventing intent the user did not express — and the whole point of V3 is to eliminate that class of failure.

**What to do when things go wrong:**

- **Flow-mapper fails to produce a graph** (returns error, empty, or `scope_exceeded: true`): STOP. Do NOT silently fall back to V2. Ask the user via `AskUserQuestion`:
  - "Flow-mapper failed / exceeded scope. Options: (a) re-run flow-mapper with a narrower scope_hint, (b) re-run with a wider scope_hint, (c) turn the flow delta off and continue with the run plan's other steps (survey with the request trace, then a free-form interview), (d) abort."
  - Execute whichever the user picks. Log the reason in `concerns.md`.

- **Flow graph is incomplete for the user's request** (interview step 3 reveals the request touches subsystems not in the graph): STOP R2. Ask the user via `AskUserQuestion`:
  - "Your request touches subsystems the flow graph doesn't cover (list them). Options: (a) re-run flow-mapper with a wider scope_hint to include those subsystems, (b) narrow the feature request to what's in the graph, (c) abort."

- **User appears ambivalent or tired mid-interview** (short answers, "whatever you think", "just pick one"): STOP. Do NOT interpret ambivalence as consent. Tell the user: "Node-by-node confirmation requires your input — I cannot make this call for you. Options: (a) take a break and resume later with `/forge:resume`, (b) explicitly pick one of the options I offered, (c) turn the flow delta off and continue with a free-form interview, (d) abort." The A-NNN transcript entry for that Q stays blank until the user actually picks.

- **Non-interactive runtime** (no stdin, `claude --print`, CI pipeline, subagent caller): abort R2 immediately with an explicit error. The error message lists the same options above. Brownfield V3 is interactive-only by design.

- **User wants to fast-forward** (volunteers "just confirm them all"): this is a user choice, not a forced decision — the user explicitly asked. Offer a single `AskUserQuestion` showing every remaining proposed hop as one block, options `confirm all` / `pick specific hops to review` / `abort`. Log the fast-forward in `concerns.md` so the session transcript records that node-by-node was skipped by user request.

**There is no failure mode in which R2 proceeds without the user's explicit input on each hop.** If the runtime cannot support that, the run aborts. The cost of aborting is one re-run; the cost of proceeding with forced decisions is a spec that describes work the user did not agree to, which corrupts every downstream phase.
