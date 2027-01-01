
## Finalization sequence

Follow this once the user has given the word to finalize. It is the only copy of the steps: the command's text, `/forge:resume` and `/forge:amend` all point here. The spec, spec review and validation phases it names are described in full below it in this file.

**Allowed while finalizing:** reading any file; writing the spec body; Glob and Grep to check references; running `forge` commands; spawning the cold reader and the spec reviewer; AskUserQuestion for what those two raise; deleting the state file.

**Not allowed:** any other command or agent; any change to the project's code; any implementation. This run writes spec documents only, and a builder works from them afterwards.

1. **Read `transcript.md` in full.** Its A-NNN index is what every citation in the spec resolves to.
2. **Work out the three typed tables from the transcript** (`## Global Invariants`, `## State Transitions`, `## Contracts`), as the spec rules for those tables below say. Do it before writing the body, so that each row comes from an answer and not from the section's own prose.
3. **Write the spec body** to the spec path in one Write call, in the format of the spec phase below and by its verbatim-fidelity rules, which say how each item is quoted and cited. The body ends at `## Codebase References`. For a MIGRATION, put `source_inventory` and `destination_naming_rule` from `state.md` into the body, because the build is checked against them.
4. **Run `forge appendix`.** It puts the whole transcript under the body as the appendix. Leave the appendix to this command, here and later: code copies the transcript exactly, and it replaces anything written there by hand.
5. **Run the cold read.** Everyone who wrote this spec sat through the interview, so its gaps are invisible to them. This step finds what a builder, who gets only the spec and the repository, would have to make up, while the user is still here to answer.

   a. **Size the spec.** Run `forge size` and show the user its `line`. It writes `spec-size.json` in the session directory. It is the measure trowel takes before it plans a build. Most real specs are over one builder's budget, and that alone is fine: the build is split into slices. The read figure counts every file under a directory the spec names, so a spec that names whole directories shows a very large number; that is how it counts, and not a problem to raise.

   b. **Spawn the cold reader**, unless the size shows 10 or fewer requirements (then skip to d). Use `subagent_type: "forge:build-reader"`, or `subagent_type: "general-purpose"` with the full content of `{{PLUGIN_ROOT}}/agents/build-reader.md` as the prompt. Give it the spec path, the project root and the session directory, and nothing from the interview: no summary, no hints about what to look for, since a reader who has been told the answer cannot see that the spec leaves it out. Pass no `model` parameter; its frontmatter decides. It writes `cold-read.json` in the session directory.

   c. **Check each finding before it reaches the user.** A reader's mistakes come back sounding as sure as its findings. For each one: confirm `spec_text` is in the spec, and for a finding about code open the file at the line given and confirm it shows what the finding says. Drop a finding that fails either check, and say in your response how many you dropped. Apply `stale_refs` to the spec directly; a corrected line number needs no question.

   d. **Turn what is left into decisions**, sorted as the interview rule "Ask only what only the user can answer" says:
      - `code_mismatch` and `conflict`: always an individual question, because either way something the user believes is wrong. Show them the spec's words and what the code does, or the two statements that collide.
      - `guess`, `untestable`, `missing_failure`: an individual question when the options differ in what the user gets; otherwise a line in one block of defaults.
      - `not_buildable`: always an individual question, because a builder that is handed one spends fix rounds on it and then reports it unmet. Say what a builder cannot do about it, and offer: keep it as a manual step for a person (it moves, with its citation, to `## Manual Steps` and gets an `MS-NNN` ID in place of its own); rewrite it as something a build can check (ask what); or drop it.
      - `forced_sequence`: ask whether the order is required. Quote the text, name the requirements it binds, and say what it costs, as "Build order" below explains: the spec is built by one builder however large it is. Options: keep the order as written | keep only the dependencies that are real (you list them) | remove it.
      - **Size.** Ask about splitting the spec when the new-code measure is more than twice the budget (`new_times_budget` above 2 in `spec-size.json`, about 150 requirements), or when the spec is over budget and the user has just kept a forced sequence. Offer: split into several specs (propose the groups: user stories that share no files and do not depend on each other), which finalizes the first group in this run and lists the rest for later runs | keep one spec.

      Record every question and answer with `forge answer`, so the requirements that change have an answer to cite. Write each question and default here as that same interview rule says under "Write every sentence the user can accept" and "Look each sentence up in the ledger": a cold-read default is as likely to collide with an interview answer as with the spec.

   e. **Write the spec again** (steps 1 to 4) when any answer changed it. If the first pass had a `conflict` or `code_mismatch` finding, run the cold reader once more on the new spec, and handle its findings the same way. Two passes are the limit, since each one costs the user another round of questions: list whatever is still open in your closing message under "Known open points", so the user starts the build knowing them.

   Skip this step only for a spec with `spec_format_version` below v2.1, which also skips the spec review.

6. **Run the spec review** (`spec_format_version: v2.1` and later), as "Phase: spec review" below describes: `forge review-brief` for the mode and the model, the spec-reviewer, `forge review`, and on a block back to the interview.
7. **Run the gate in code:** `forge validate --seal`, as "Phase: validation" below describes. Fix every failure it lists and run it again until it prints `ok` true. That line is the result; your own check is not. On a pass, `--seal` writes `spec.json` beside the spec and a `sealed_by:` line into the spec's frontmatter: a hash of the spec as validated, which trowel checks before it builds. Leave `spec.md` as it is after this step, because any edit breaks the seal; when one is needed, run this step again after it.
8. **Delete the state file.** It marks an interview as unfinished, and the gate has taken what it needed from it. Keep `transcript.md`: it is the working record, and `/forge:amend` continues it.
9. **Write the run's report.** Run `forge report`. It writes `report.md` in the session directory from what the commands recorded: where the time went by phase, how many questions were asked and how many came after the spec was written, what the reviewer found in each round, and how many earlier answers were replaced. Show the user its `summary` in one line and the path.
10. **Write the build handoff.** Run `forge handoff`. It prints the handoff as `text` and writes `handoff.md` in the session directory. It works out the `/trowel:build` and `/foundry:start` commands for this spec, with their flags, from the spec's size and from the earlier trowel and foundry runs in this repository, so the user can paste one into a new session. Show `text` to the user as the last thing before the promise, command blocks unchanged. You may correct a flag only from something the user said in this interview (the URL the app runs at, a cap they asked for), and say which answer it came from; add nothing else, because a flag with no source changes a build the user did not ask to change.
11. **Output `<promise>SPEC FORGED</promise>`.** It is unreachable until the spec review has passed and `forge validate` has printed `ok` true, because it tells the user the spec is ready to build.
12. **Stop.** The handoff is the only next step you give: no offer to implement, start a build, change code or run further commands. The spec is the deliverable; a builder builds it.

### Requirement classification

Every requirement is Locked, Flexible or Informational, and a builder treats each differently: it implements Locked exactly, uses judgement on Flexible, and reads Informational as context. The spec phase's verbatim-fidelity rules say how each is written. To sort them:

- The user said "must", "exactly", "require" → **Locked**, when an answer, or the description of the option they picked, states the decision in words you can quote. Without such words it is Flexible, or a question to ask again.
- The user described the behaviour they want and left the approach open → **Flexible**.
- The user gave background → **Informational**. Every research finding that is not a requirement also goes here, so the builder sees it.

### Build order

The spec's `## Build Order` section holds only dependencies the user or a source document stated, each cited, or the one line "None — no build order was requested; the builder plans its own." A builder reads a total order as "this cannot be split or run in parallel", so an order nobody asked for costs the user a slower and less reliable build.

In a combined or grouped spec, write the dependencies between units exactly as the source and the user state them: "card 50 needs card 54" is a dependency; a list the source merely prints in some order, or units walked through in some order during the interview, is not. If the source demands a strict total order, quote the sentence and cite it.

---
