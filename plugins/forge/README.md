<p align="center">
  <b>forge</b> — the codebase-aware specification engine for Claude Code.<br/>
  <i>Forge plans. Trowel builds.</i>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/forge-4.17.1-1E88E5?style=flat-square" alt="forge 4.17.1"/>
  <img src="https://img.shields.io/badge/guild-pipeline-1E88E5?style=flat-square" alt="guild pipeline"/>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-8E44AD?style=flat-square" alt="Claude Code plugin"/>
  <img src="https://img.shields.io/badge/license-MIT-2E7D32?style=flat-square" alt="MIT license"/>
</p>

<p align="center">
  <a href="../../README.md">← back to the Guild marketplace</a>
</p>

---

## What it is

Forge is a Claude Code plugin that runs a structured **specification interview** against your existing codebase and produces a sealed `spec.md` (and `flow-delta.json` on brownfield runs) that a builder can execute unattended: [trowel](../trowel), the preferred builder, or [foundry](../foundry). It does not write code. It does not propose features. Its single job is to capture what you actually want, ground it in what already exists, and lock it into a citation-backed artifact that survives the trip to the build engine.

The artifact is the deliverable. Every mechanism in Forge exists to keep that artifact intact.

---

## Mental model

```mermaid
flowchart TB
    idea([Your idea]) --> Rpre
    Rpre[R-pre RUN PLAN] --> R0
    R0[R0 SURVEY — survey agents] --> R1
    R1[R1 SYNTHESIZE — reality.md] --> R15
    R15[R1.5 RESEARCH] --> R2
    R2[R2 INTERVIEW + implicit-fact extraction] --> R3
    R3[R3 SPEC + typed tables] --> R34
    R34[R3.4 COLD READ — size + build reader] --> R35
    R35[R3.5 PROBE — adversarial review] --> R4
    R4[R4 VALIDATE + SEAL — validate-spec.py] --> spec[(spec.md + build command)]
    spec ==> trowel([→ trowel, preferred])
    spec -.-> foundry([→ foundry])
    trowel -.->|report: /forge:amend| R2
```

Forge has no modes to pick. Before the survey it takes a first look at your request and the code it touches, and decides each step: the survey is scoped to the directories the request touches; the request is traced through the code when it names code that exists, so the interview asks about every place where the request assumes something the code does not do; online research runs only when the request adds or leans on a dependency; and the interview is as long as the open decisions need. Forge prints this run plan and goes on, asking first only when the target is unclear, the plan is expensive, or the work is already divided into units. `--brownfield` is opt-in, meant for a single-flow feature built with Foundry: it adds a `flow-mapper` agent before R2 so the interviewer walks you through hop-by-hop confirmation against an LSP-anchored graph. `--standard`, `--greenfield` and `--cosmetic` remain as shortcuts that fix some steps on or off.

---

## Phases

| Phase | What it does | Outputs |
|---|---|---|
| **R-pre RUN PLAN** | Takes a first look at the request and its target code, classifies the spec type, checks whether the work is already divided into units, and decides which of the steps below run | `survey/run-plan.md`, `state.md` run_plan and spec_type fields |
| **R0 SURVEY** | Survey agents (`general-purpose`, because each reads whole function bodies and writes its own file, which an `Explore` agent cannot) map architecture, data, surface, and infra of the target directories in parallel (4 agents, or 1 for a small target); when the request names existing code each also traces the request through it and lists where it assumes something the code does not do | `survey/architecture.md`, `survey/data.md`, `survey/surface.md`, `survey/infra.md` |
| **R1 SYNTHESIZE** | Merges survey outputs into one grounded reality document | `survey/reality.md` |
| **R1.5 RESEARCH** | Runs when the request adds, upgrades or leans on a dependency or external API: targeted online research for library versions, API shapes, common gotchas | inline citations in subsequent stages |
| **R2 INTERVIEW** | Adaptive `AskUserQuestion` interview that asks individually only the decisions the code cannot settle and puts the rest to you as blocks of defaults; brownfield mode adds flow-graph + node-by-node hop confirmation; **INTV-01** captures implicit environmental facts as `A-AUTO-NNN` entries | `transcript.md` (every answer tagged `A-NNN` with `[IMPLICIT_FACT:*]` markers) |
| **R3 SPEC** | Writes `spec.md` with typed `## Global Invariants` / `## State Transitions` / `## Contracts` tables (**TYPE-01**); brownfield runs additionally write `flow-delta.json` | `spec.md`, optional `flow-delta.json` |
| **R3.4 COLD READ** | Sizes the spec against one builder's budget, then a reader that saw neither the interview nor the survey reads the draft spec and the code it names and lists what a builder would have to guess, what cannot be checked, what conflicts, where spec and code disagree, and what forces one sequential build. You answer the findings before the spec is reviewed | `spec-size.json`, `cold-read.json` |
| **R3.5 PROBE** | Adversarial reviewer (**PROBE-01**) checks the draft spec against the transcript and reports every contradiction it can ground in one pass, with no cap; after you settle them, the next round re-checks only those flags and what changed since, and a clean re-check is followed by one more full pass before the spec can be sealed | `spec-review.json`, one `spec-review-N.json` per round |
| **R4 VALIDATE** | `validate-spec.py` mechanically checks file references, citations, coverage, verbatim Locked-fidelity, and `spec_format_version` frontmatter (**TYPE-02**), then `--seal` stamps the spec with a hash of its content | non-zero exit on any failure; `sealed_by:` in the frontmatter |
| **Report** | `forge report` writes where the time went by phase, the questions asked (and how many came after the spec was written), each review round's flags, and how many earlier answers were replaced | `report.md` |
| **Build handoff** | `build-handoff.py` reads the spec's size and the earlier trowel and foundry runs in the repository and prints a complete command for each builder, trowel first, with the reason for every flag | paste-ready `/trowel:build` and `/foundry:start` commands |

---

## What you'll write to disk

```
forge-specs/
└── {feature-slug}/
    ├── spec.md            # The locked spec; its transcript appendix is attached by `forge appendix`
    ├── transcript.md      # Every answer, tagged A-NNN; written only by `forge answer`
    ├── decisions.md       # The ledger: one line per settled point, kept by `forge answer`
    ├── events.jsonl       # When each forge command ran
    ├── report.md          # Where the time went, questions, review rounds
    ├── start.md           # The session's opening instructions
    ├── state.md           # Run plan + spec_type + phase (kept current by forge; `forge status` works it out from the files)
    ├── spec-size.json     # R3.4 — the spec against one builder's budget
    ├── cold-read.json     # R3.4 — the cold reader's findings
    ├── phases/            # The later phases' rules, read when the run reaches each
    ├── flow-delta.json    # brownfield runs only — packet-derived hops
    └── survey/
        ├── reality.md
        ├── architecture.md
        ├── data.md
        ├── surface.md
        └── infra.md
```

The `spec.md` carries:

- **Frontmatter** — `spec_format_version: v2.1` (TYPE-02); legacy `v2.0` is forward-compatible.
- **Three typed tables** (TYPE-01) — `## Global Invariants`, `## State Transitions`, `## Contracts`. Every row carries a `[from A-NNN]` citation. Foundry F0.5 propagates each table byte-identical into every casting prompt; PROBE / TEST / INTENT verifications all key off these tables.
- **Tagged requirements** — `A-NNN` (transcript), `US-NNN` (user story), `FR-NNN` (functional req), `NFR-NNN` (non-functional), `AC-NNN` (acceptance), `GI-NNN` (global invariant), `ST-NNN` (state transition), `CT-NNN` (contract).
- **Requirement classification** — every item tagged `Locked` (implement exactly, verbatim transcript citation required), `Flexible` (teammate discretion), or `Informational` (context only).
- **`## Manual Steps`** — work no build can do (`MS-NNN`: a DNS change, a secret to create). Trowel carries the section into its report and neither builds nor judges it.
- **The seal** — `sealed_by: forge validate-spec.py sha256:…`, written at R4. Any edit after it breaks the seal and trowel refuses the build; `/forge:amend` re-seals.
- **Verbatim transcript appendix** — the source of truth Locked items must quote.

---

## Slash commands

| Command | What it does |
|---|---|
| `/forge:plan "<feature description>"` | Run the full interview; produces `spec.md` |
| `/forge:resume` | Pick up an interrupted interview from `state.md` |
| `/forge:amend [RUN]` | After a trowel build: decide what its report left open, update the spec, get the command for the next build |
| `/forge:cleanup` | Remove all interview state files for a run |
| `/forge:help` | Show plugin help |

---

## After the spec

**Build it.** The run ends with a `## Build this spec` block: one complete command per builder, to paste into a new session.

```
/trowel:build forge-specs/workloads-page/spec.md
```

[trowel](../trowel) is the preferred builder and comes first. The foundry command follows it for the cases that need foundry: a browser audit (`--url`), a MIGRATION spec, a flow delta, `--temper` or `--nyquist`. Flags are chosen from what is on disk, for example a higher `--max-agents` when the spec is over one builder's budget, sized from earlier split builds in the repository.

**Amend it.** A build can leave things open: a requirement not met, a gap a fixer disputed, a step only a person can take. `/forge:amend [RUN]` reads that trowel run's report, sorts what is open, asks you the decisions, records them in the transcript, updates and re-seals the spec, and prints the follow-up command (`/trowel:build … --after RUN`), which builds on top of the earlier run's code. Trowel's report names this command on its **Next** line when it applies.

---

## Agents

| Agent | Used in | Notes |
|---|---|---|
| `researcher.md` | R1.5 | Targeted ecosystem research per identified domain |
| `build-reader.md` | R3.4 | Cold read of the draft spec against the code, with no interview context; emits `cold-read.json` |
| `spec-reviewer.md` | R3.5 (PROBE-01) | Adversarial review of the draft spec; emits `spec-review.json` with a binary block/pass verdict |

Forge's own interview thread — R1 SYNTHESIZE, R1.75, R2 INTERVIEW, R3 SPEC and R4 VALIDATE — and its R0 survey agents all run on your **session model**, so `/model` already steers them. Of the agents above, the cold reader and the spec reviewer follow the session model too (`model: inherit`); only the researcher is pinned, to `sonnet`.

---

## Model selection

Forge declares one `userConfig` option, `model`, in `.claude-plugin/plugin.json`. It moves a curated subset of agents onto a different model without editing a single frontmatter pin.

| Property | Value |
|---|---|
| Option key | `model` |
| Accepted values | `opus`, `sonnet`, `haiku`, `fable`, `inherit` |
| Any other value | Refused, with a message naming the accepted set |
| Unset | No model parameter is emitted at any spawn; each agent's frontmatter governs. `forge:spec-reviewer` and `forge:build-reader` say `inherit`, so they run on your session model: the spec is never checked by a weaker model than the one that wrote it |

Set it per plugin, under `pluginConfigs[<plugin-id>].options`. For one session, pass it inline:

```bash
claude --settings '{"pluginConfigs": {"forge@guild": {"options": {"model": "fable"}}}}'
```

To persist it, put the same `pluginConfigs` block in `~/.claude/settings.json`. The sources honored are, in precedence order: managed settings, `--settings`, then user settings — project and local settings are ignored for it. The `${user_config.model}` substitution happens when the plugin's MCP server launches, so a change takes effect on the next session start. (Both forms verified live; the flat shape without the `options` level silently delivers nothing.)

**The option is declared per plugin.** Forge and Foundry each declare their own identically-named `model` option, and there is no shared cross-plugin store. Set it once under `forge@guild` and once under `foundry@guild` if you want both steered.

### What the option reaches

| Agent | Baseline pin | Steerable by `model`? |
|---|---|---|
| `forge:spec-reviewer` | `inherit` (your session model), `effort: high` (was opus) | Yes |
| `forge:build-reader` | `inherit` (your session model), `effort: high` (was opus) | No |
| `foundry:flow-mapper` † | opus, `effort: high` (was sonnet) | Yes |
| `foundry:teammate` ‡ | opus, `effort: xhigh` | Yes — but by **foundry's** option, not this one |
| `foundry:assayer` | opus, `effort: max` | No — fixed baseline |
| `foundry:intent-carrier` | opus, `effort: max` | No — fixed baseline |
| `foundry:test-observations-adjudicator` | opus, `effort: max` | No — fixed baseline |
| `foundry:pattern-mapper` | opus (was sonnet) | No — fixed baseline |
| `foundry:spec-test-deriver` | opus, `effort: high` (was sonnet) | No — fixed baseline |

† `foundry:flow-mapper` ships in **foundry**, not forge — but `/forge:plan`'s V3 brownfield R0 flow-map step is its only spawn site, so the value that steers it is **forge's** `model` option, the one set under `forge@guild`. The identically-named option under `foundry@guild` never reaches it, because foundry has no flow-mapper spawn site of its own.

‡ Not by forge's option. `foundry:teammate` ships in **foundry**, and every one of its spawn sites is foundry's — the CAST and GRIND `agent_config` foundry's MCP server hands the Foundry Lead. `/forge:plan` never spawns a teammate, so nothing set under `forge@guild` can reach it. Set the option under `foundry@guild` to steer CAST and GRIND. **Set only `forge@guild` and teammate stays on its frontmatter pin, with no diagnostic** — an option that reaches nothing looks exactly like one that was never set.

**Which option steers which agent.** Each of the three is reached by exactly one plugin's option, because each has exactly one spawn site: `forge:spec-reviewer` (R3.5) and `foundry:flow-mapper` (V3 brownfield R0) both spawn from `/forge:plan`, so **forge's** option under `forge@guild` steers both; `foundry:teammate` spawns only from foundry's MCP server, so **foundry's** option under `foundry@guild` steers it. Setting one plugin's option never moves an agent the other plugin spawns, and the plugin an agent *ships* in does not decide which option reaches it — the plugin that *spawns* it does.

`forge:spec-reviewer` is the only agent forge itself ships that the option reaches. Every agent not listed above keeps the model it ships with and is not reachable at any setting: `forge:researcher` stays sonnet, foundry's `tracer`, `flow-tracer`, `nyquist-auditor` and `researcher` stay sonnet, and foundry's four haiku agents stay haiku. **No agent in any plugin other than forge and foundry changes model at any setting of this option.**

### How the value is delivered

Frontmatter pins are always literal. An agent declaring `model: ${user_config.model}` fails at spawn time — the placeholder reaches the model resolver unsubstituted — so the option can never rewrite a pin. Each pin is the floor, and the configured value is applied at spawn time on top of it.

Forge ships no MCP server, so the value travels through command content instead, and code decides what it means. `/forge:plan` hands the option to code as text, in a command the session runs right after `init` (`forge model-option --value '${user_config.model}'`; `/forge:amend` does the same on `forge amend-brief`). It is not on the `!` line that runs `init`: Claude Code runs that line without substituting the option, so the placeholder arrived there untouched. `forge.py` checks it once: an empty string is an unset option, a `${...}` placeholder still in place means nothing substituted it, one of `opus`, `sonnet`, `haiku`, `fable`, `inherit` is kept for the session, and anything else stops the run with a message naming the five accepted values. The command prints which of these it was as `model_option`, so you can see whether your setting arrived.

The session then gets the model from code, not from prose: `forge review-brief` prints `model` and a `spawn` line for `forge:spec-reviewer` at R3.5, and `forge status` prints `model` for `foundry:flow-mapper` at the V3 brownfield R0 step (the † agent above). No other spawn takes it: `forge:researcher` at R1.5 keeps its own frontmatter pin, and the survey agents, the cold reader and the interview main thread keep inheriting your session model. **An unset option yields no `model` parameter at all**, so the agent's own frontmatter decides. Because the value is kept with the session, a resumed session and a later `/forge:amend` use the option too. Foundry's half of the pilot uses a different path: its MCP server receives the value as an environment variable and owns the policy centrally.

### If you cannot reach the configured model

A blocked model does not fail the spawn. Claude Code checks the value against your organisation's `availableModels` allowlist; for a blocked family alias it runs the subagent on the newest permitted version of that family, and for any other blocked value — or when the allowlist permits no version of the family at all — it runs the subagent on the **inherited model** instead, warning in interactive sessions and naming both models.

`fable` in particular is a Covered Model with mandatory 30-day retention and is **not available under Zero Data Retention**, so ZDR-bound consumers get the inherited model rather than a failed run. Forge stays fully usable without `fable`.

---

## Scripts

| Script | What it does |
|---|---|
| `scripts/forge` (`forge.py`) | The one command line the session runs. Each command prints one JSON line: `init`, `model-option`, `status`, `answer`, `ledger`, `size`, `appendix`, `review-brief`, `review`, `validate`, `handoff`, `amend-brief`, `report`. `status` works out a session's phase from its files (for `/forge:resume`) and prints the spawn model; `appendix` attaches the transcript to the spec, and `validate` refreshes it before the gate; `answer` counts questions against `--max-questions`. The scripts below are what it runs |
| `scripts/session.py` | Creates the session directory and assembles the session's instructions from `prompts/`; run by `forge init` |
| `prompts/` | The words of every instruction, one file per phase. `session.py` decides which a run gets and fills in the session's values |
| `scripts/validate-spec.py` | Deterministic R4 gate; verifies citations, coverage, verbatim Locked-fidelity, frontmatter version. Exits non-zero on any failure. `--seal` stamps a passing spec |
| `scripts/validate_spec_review.py` | Checks the R3.5 reviewer's `spec-review.json` |
| `scripts/spec-size.py` | R3.4: measures the spec against one builder's budget |
| `scripts/build-handoff.py` | The build commands printed at the end of a run and after an amend |
| `scripts/amend-brief.py` | Reads a trowel run's report into the brief `/forge:amend` works from |

---

## Tests

```bash
cd plugins/forge && uv run --with pytest pytest -q
```

Current baseline: **106 passed + 1 skipped** (synthetic-fixture suite). The skipped test is `test_typed_sections.py`'s Plan 02-03 gate — it waits for `check_typed_sections` to be extracted into an importable module.

---

## What's new

| Version | Adds |
|---|---|
| 4.14.0 | A default is checked against every earlier answer before it is offered; a changed answer is recorded with a `**Replaces:**` line and the validator refuses a spec that still carries the replaced words |
| 4.15.0 | Defaults and options are written so they cannot collide (one decision per sentence, named scope, no restated answers) and each is looked up in a ledger of settled points, `decisions.md`, before it is offered |
| 4.17.1 | The `model` option reaches code again: `/forge:plan` passes it in a command of its own (`forge model-option`), because Claude Code does not substitute it on the `!` line |
| 4.17.0 | The prompts no longer contradict each other (the run plan comes first everywhere; research and implicit facts follow it). Code does what prompts used to ask for by hand: `forge appendix` attaches the transcript, `forge status` works out the phase, `forge init` reads the `model` option, `forge answer` counts `--max-questions`. The finalization sequence is in the session's phase files; survey agents are `general-purpose`; no `draft.md` |
| 4.16.0 | One `forge` command line, one JSON line per command: `forge answer` is the only writer of the transcript and keeps the decision ledger in code. The reviewer reports every contradiction in one pass and then re-checks only its flags. `report.md` with timings and counts. A short `/forge:help`, tested against the commands and flags it describes. `setup-forge.sh` is gone: its text is in `prompts/` and its logic in `session.py` |
| 4.13.0 | The seal (`validate-spec.py --seal`); `## Manual Steps`; each later phase's rules read from a file when the run reaches it |
| 4.12.0 | `/forge:amend` |
| 4.11.0 | Verification commands are written with their directory |
| 4.10.0 | Each rule stated once (the command's instructions halved); the build handoff |
| 4.9.0 | A build order only when someone asked for one |
| 4.8.0 | R3.4 cold read and size check |
| 4.7.0 | Fewer interview questions; a requirement quotes the decision, not an option label |
| 4.6.0 | A run plan per run; no mode to pick |

## What's new since v4.2.0

Forge ships four additions over the v4.2.0 base:

- **INTV-01** — implicit-fact extraction at R2
- **TYPE-01** — typed Global Invariants / State Transitions / Contracts tables at R3
- **TYPE-02** — `spec_format_version` frontmatter at R4 (legacy `v2.0` builds unchanged)
- **PROBE-01** — adversarial spec review at R3.5

Each is verified by the synthetic-fixture suite. Empirical proof from a live cross-cohort matrix is tracked separately and ships in a future milestone.

---

## Why Forge does not build

The split is load-bearing. An interviewer that also writes code is biased toward asking questions whose answers it knows how to implement. An interviewer that hands the spec to a different process across a frozen boundary asks questions about *the user's actual problem*. Forge is engineered to be a worse builder than it is an interviewer — by construction, it cannot do the build, so it doesn't try.

What Forge writes is what the builder reads, byte for byte. Every `[from A-NNN]` citation, every `Locked:` quote, every typed-table row survives the trip, and the seal proves it.

Forge plans. Trowel builds.
