---
description: "Explain the Forge workflow and available commands"
---

# Forge Help

Please explain the following to the user:

## What is Forge?

**Forge plans. Trowel builds.**

Forge is a codebase-aware specification engine for Claude Code. It runs parallel codebase research before asking a single question, then walks you through a grounded interview, then writes a foundry-ready spec with classified, citation-backed requirements.

Unlike traditional spec interviews that ask generic questions, Forge:

- **Surveys your codebase first** with 4 parallel Explore agents.
- **Researches the ecosystem** for stale-knowledge invalidation and feature-shape orientation.
- **Plans each run from a first look** at your request and the code it touches: which directories to survey, whether to trace the request, whether online research is needed, and how long the interview should be.
- **Traces your request through the code** and asks about every place where it assumes something the code does not do.
- **Notices work that is already divided** into cards or tickets and asks whether you want one spec per unit.
- **Grounds every question** in real code and verified library facts.
- **Asks only what you alone can answer.** Decisions forge would recommend anyway come to you as a numbered block of defaults to accept or change, not one question each.
- **Produces foundry-native specs** with tagged requirement IDs, verbatim transcript appendix, and (for brownfield) a flow delta against the existing system.

## How it works

```
R-pre: RUN PLAN     -> first look at the request and its target code; decides the steps below
R0:    SURVEY       -> Explore agents map the target directories and trace the request through them
R1:    SYNTHESIZE   -> Merge findings into reality.md
R1.5:  RESEARCH     -> Targeted online research, when the request adds or leans on a dependency
R2:    INTERVIEW    -> Multi-round adaptive interview
                       (brownfield mode: flow-mapper + node-by-node hop confirmation)
R3:    SPEC         -> Generate foundry-ready spec.md (and flow-delta.json if brownfield)
R3.4:  COLD READ    -> Size the spec; a reader with no interview context finds what a builder would have to guess
R3.5:  SPEC REVIEW  -> Adversarial check of the spec against the transcript
R4:    VALIDATE     -> Verify references, citations, coverage, verbatim fidelity
```

## The run plan

Forge has no modes to choose between. Before the survey it takes a first look and decides each step:

| Step | Runs when |
|---|---|
| Survey | The directories your request touches hold code. It is scoped to them, not the whole repository. A new directory gets a short read of its nearest sibling for conventions. |
| Request trace | Your request names code that exists. Mismatches between the request and the code become interview questions. |
| Research | Your request adds or upgrades a dependency, or relies on an external API or version-specific behaviour. |
| Interview | Always. Its length follows the number of open decisions. |
| Flow delta (brownfield) | Only with `--brownfield`: a flow graph and hop-by-hop interview for a single-flow feature built with Foundry. |

Forge prints the plan and goes on. It asks you first only when the target is unclear, two spec types fit, the work is already divided into cards or tickets, the plan is expensive, or a flag contradicts what it found.

## Commands

### `/forge:plan <FEATURE_NAME> [OPTIONS]`

Start a new specification interview.

```
/forge:plan "user authentication"
/forge:plan "payment processing" --context docs/PRD.md
/forge:plan "search feature" --focus src/search,src/api
/forge:plan "new dashboard" --first-principles
/forge:plan "fresh project" --no-survey --greenfield
```

**Options:**
- `--context <file>` — initial context file (PRD, prior research, requirements doc)
- `--output-dir <dir>` — where the final spec goes (default: `docs/specs`)
- `--focus <dirs>` — comma-separated directories to focus the survey on
- `--first-principles` — challenge assumptions before detailed gathering
- `--no-survey` — skip the survey, request trace and research (empty projects)
- `--standard` — fix the survey and the request trace on
- `--brownfield` — turn the flow delta on (flow graph and hop-by-hop interview; for a single-flow feature built with Foundry)
- `--greenfield` — fix the request trace off; the survey reads only for conventions
- `--cosmetic` — fix the request trace and research off, with a short interview

### `/forge:resume`

Resume an interrupted interview. Lists in-progress sessions, lets you select one, picks up at the exact phase where it left off.

### `/forge:amend [TROWEL_RUN]`

After a build. Reads the trowel report (the latest finished run of a forge spec, or the one named), sorts what it left into unfinished work and decisions, asks you only the decisions (a dispute between the spec and the code, a requirement that needs a person, one that cannot be checked), records the answers in the transcript, updates the spec through the same review and validator gates, and prints the command for the next build.

### `/forge:cleanup`

Clean up Forge state files. Asks whether to remove state only or state + survey data. **Does not** delete completed specs in `docs/specs/`.

### `/forge:help`

Show this help.

## Survey agents

During R0, Forge spawns 4 parallel Explore agents:

| Agent | Explores | Discovers |
|---|---|---|
| **Architect** | Package structure, layers, patterns | How the app is organized |
| **Data** | Models, schemas, data flow | What data structures exist |
| **Surface** | APIs, routes, UI, exports | What's exposed and extensible |
| **Infra** | Tests, CI, deps, config | Tooling and operational patterns |

Survey output lives at `docs/recon/{feature-slug}/survey/`. R1 merges it into `reality.md`.

## Output artifacts

**During the run:**
- `forge-specs/{slug}/state.md` — phase + progress
- `forge-specs/{slug}/transcript.md` — verbatim Q/A record (source of truth for R3)
- `docs/recon/{slug}/survey/` — raw survey findings
- `docs/recon/{slug}/reality.md` — synthesized codebase reality
- `docs/recon/{slug}/research/` — R1.5 research findings
- `docs/recon/{slug}/flow-graph.json` — brownfield only

**Final:**
- `docs/specs/{slug}/spec.md` — the foundry-ready spec
- `docs/specs/{slug}/flow-delta.json` — brownfield only

## Spec format

Forge specs use foundry-native ID schemes:

- **US-NNN** — User Stories
- **FR-NNN** — Functional Requirements
- **NFR-NNN** — Non-Functional Requirements
- **AC-NNN** — Acceptance Criteria
- **VC-NNN** — Verification Criteria
- **GI-NNN** — Global Invariants (architectural placement, cross-cutting rules)
- **OT-NNN** — Observable Truths

Every requirement is classified `Locked` (implement exactly), `Flexible` (teammate discretion), or `Informational` (context only). Locked requirements quote the user verbatim with a transcript citation. The full transcript is embedded as an appendix.

## Verbatim-fidelity gate

R4 runs a deterministic Python validator that refuses to finalize a spec until:

- Every Locked requirement is a byte-identical substring of its cited transcript answer.
- Every bullet, table row, and sentence in tracked sections has a citation marker.
- Every A-NNN in the transcript is cited somewhere in the spec body (no silent drops).
- The spec has a populated `## Global Invariants` section and embeds the transcript verbatim.

If any check fails, R3 has to fix it before R4 will pass.

## Complete workflow

```
1. Forge plans:    /forge:plan "my feature"
2. Trowel builds:  /trowel:build forge-specs/my-feature/spec.md
3. Forge amends:   /forge:amend        (only when the build report leaves decisions open)
```

Forge prints the exact build command at the end of step 1. Trowel is the preferred builder. Foundry builds the same spec (`/foundry:start "my feature" --spec forge-specs/my-feature/spec.md`) and is the one to use for a browser audit, a MIGRATION spec, a brownfield flow delta, `--temper` or `--nyquist`.

Forge plans. Trowel builds. You ship.
