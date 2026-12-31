---
description: "Explain how forge plans a spec and what its commands and flags do. Use when the user asks what forge is, which forge command or flag to use, what a phase or a file in a forge session directory is for, or why a forge run stopped."
---

# forge help

Explain the following to the user, compactly and in your own words.

## What forge is

**Forge plans. Trowel builds.** `/forge:plan <feature>` reads the code a request touches, asks you only what you alone
can decide, and writes a spec a builder can work from: every requirement cited to an answer you gave, checked in code,
and sealed. It is a set of instructions for the planning session plus one `forge` command line that does the steps that
must not be left to judgement. Three agents of its own (researcher, cold reader, reviewer), no MCP server.

## The flow

1. **Run plan**: a first look at the request and the code it names decides which steps below run. Forge prints the plan
   and goes on; it asks first only when the target is unclear, the work is already divided into cards, or the plan is
   expensive.
2. **Survey**: Explore agents read the target directories (not the whole repository) and trace the request through
   them. Where the request assumes something the code does not do, that becomes a question.
3. **Research**: only when the request adds or leans on a dependency or an external API.
4. **Interview**: decisions only you can make are asked one at a time; the rest come as numbered blocks of defaults to
   accept or change. Every answer is recorded by `forge answer`, which also keeps a ledger of what is settled
   (`decisions.md`); each new default and option is looked up there before you see it, so a later one does not quietly
   contradict an earlier one.
5. **Spec**: written when you say "done". Locked requirements quote your answers word for word.
6. **Cold read**: the spec is sized against one builder's budget, and a reader that saw neither the interview nor the
   survey lists what a builder would have to guess. Those become questions too.
7. **Review**: a reviewer checks the spec against the transcript and reports every contradiction in one pass. After
   you settle them it re-checks only those flags and what changed, then reads the whole spec once more before it is
   sealed.
8. **Validate and seal**: `forge validate` checks citations, coverage and word-for-word fidelity in code and stamps the
   spec with a hash; trowel refuses a spec edited after that.
9. **Report and handoff**: `report.md` says where the time went, how many questions were asked and what the reviewer
   found; the handoff is the build command to paste into a new session.

## Commands

- `/forge:plan <feature> [flags]`: start a spec.
- `/forge:resume`: continue an interrupted one from the phase it stopped in.
- `/forge:amend [TROWEL_RUN]`: after a build, turn what the report left open into decisions, update and re-seal the
  spec, and print the next build command.
- `/forge:cleanup`: remove forge's state files. Finished specs are kept.

## Flags of `/forge:plan`

- `--context FILE`: a brief, PRD or earlier spec to start from.
- `--prompt TEXT`: what you want from this run, in a sentence.
- `--focus DIRS`: comma-separated directories to survey.
- `--output-dir DIR`: where the session directory goes (default `forge-specs`).
- `--first-principles`: challenge the request's assumptions before the detailed questions.
- `--no-survey`: skip the survey, request trace and research (an empty project).
- `--standard`, `--greenfield`, `--cosmetic`: fix steps of the run plan on or off instead of letting the first look
  decide. `--brownfield` adds a flow graph and a hop-by-hop interview, for a single-flow feature built with Foundry.

## Where things are

Everything for a run is in `forge-specs/<slug>/`: `spec.md` (the deliverable), `transcript.md` (every question and
answer, verbatim), `decisions.md` (the ledger), `report.md`, `handoff.md`, and the survey under `survey/`.

## After forge

```
/trowel:build forge-specs/<slug>/spec.md
/forge:amend            (only when the build report leaves decisions open)
```

Forge prints the exact build command at the end. Foundry builds the same spec and is the one to use for a browser
audit, a MIGRATION spec or a brownfield flow delta.

The reasons for each step are in the plugin's README.
