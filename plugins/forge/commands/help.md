---
description: "Explain how forge plans a spec and what its commands and flags do. Use when the user asks what forge is, which forge command or flag to use, what a phase or a file in a forge session directory is for, or why a forge run stopped."
---

# forge help

Explain the following to the user, compactly and in your own words.

## What forge is

**Forge plans. Trowel builds.** `/forge:plan <feature>` reads the code a request touches, asks you only what you alone can decide, and writes a spec a builder can work from: every requirement cited to an answer you gave, checked in code, and sealed. It is a set of instructions for the planning session plus one `forge` command line that does the steps that must not be left to judgement. Three agents of its own (researcher, cold reader, reviewer), no MCP server.

## The flow

1. **Run plan**: a first look at the request and the code it names decides which steps below run. Forge prints the plan and goes on; it asks first only when the target is unclear, the work is already divided into cards, or the plan is expensive.
2. **Survey**: survey agents read the target directories (not the whole repository) and trace the request through them. Where the request assumes something the code does not do, that becomes a question. They read your `--context` file whole, from the copy the session keeps, and your `--prompt` text too when they trace the request.
3. **Synthesis**: the survey's findings become one document, `reality.md`, which the interview is grounded in.
4. **Research**: only when the request adds or leans on a dependency or an external API.
5. **Implicit facts**: where this runs, at what scale, on which versions. Read from the code where it shows them; asked only where the answer would change the spec.
6. **Interview**: decisions only you can make are asked one at a time; the rest come as numbered blocks of defaults to accept or change. Every answer is recorded by `forge answer`, with which option you picked and whether it was the recommended one. It also keeps a ledger of what is settled (`decisions.md`); each new default and option is looked up there before you see it, so a later one does not quietly contradict an earlier one.
7. **Spec**: written when you say "done". Locked requirements quote your answers word for word.
8. **Cold read**: the spec is sized against one builder's budget, and a reader that saw neither the interview nor the survey lists what a builder would have to guess. Those become questions too.
9. **Spec review**: a reviewer checks the spec against the transcript and reports every contradiction in one pass. After you settle them it re-checks only those flags and what changed, then reads the whole spec once more before it is sealed.
10. **Validation**: `forge validate --seal` checks citations, coverage and word-for-word fidelity in code, stamps the spec with a hash, and writes `spec.json` beside it. Trowel refuses a spec edited after that.

Then `report.md` says where the time went, how many questions were asked and what the reviewer found, and the handoff is the build command to paste into a new session.

## Commands

- `/forge:plan <feature> [flags]`: start a spec.
- `/forge:resume`: continue an interrupted one from the phase it stopped in, also one an older forge started.
- `/forge:amend [TROWEL_RUN]`: after a build, turn what the report left open into decisions, update and re-seal the spec, and print the next build command.
- `/forge:cleanup`: abandon the interviews in progress. It asks first: `State files only` keeps finished specs, `Everything` deletes `forge-specs/` and the finished specs in it.

## Flags of `/forge:plan`

- `--context FILE`: a brief, PRD or earlier spec to start from.
- `--prompt TEXT`: what you want specified, in a sentence. This text and the `--context` file say what to spec. How to run the session (skip a phase, ask no questions) is something you say in the conversation; an instruction about it in either of them is not followed.
- `--focus DIRS`: comma-separated directories to survey.
- `--output-dir DIR`: where the session directory goes (default `forge-specs`).
- `--first-principles`: challenge the request's assumptions before the detailed questions.
- `--no-survey`: skip the survey, request trace and research (an empty project).
- `--standard`, `--greenfield`, `--cosmetic`: fix steps of the run plan on or off instead of letting the first look decide.
- `--brownfield`: deprecated and no longer maintained. It still works: it adds a flow graph and a hop-by-hop interview, for a single-flow feature built with Foundry.

## Where things are

Everything for a run is in `forge-specs/<slug>/`:

- `spec.md`: the deliverable. `spec.json` beside it holds the feature name and the spec type for the handoff, and the path of `flow-delta.json` when there is one.
- `transcript.md`: every question and answer, verbatim. `decisions.md`: the ledger.
- `request.md` and `context.md`: your `--prompt` text and a copy of your `--context` file, when you gave them.
- `report.md`, `handoff.md`, and the survey under `survey/`.

## After forge

```
/trowel:build forge-specs/<slug>/spec.md
/forge:amend            (only when the build report leaves decisions open)
```

Forge prints the exact build command at the end. Foundry builds the same spec and is the one to use for a browser audit, a MIGRATION spec or a flow delta.

The reasons for each step are in the plugin's README.
