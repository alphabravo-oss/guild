
## FINALIZATION SEQUENCE

Follow this when the user says "done", "finalize", "finished", or similar. It is the only copy of the steps: the command's text, `/forge:resume` and `/forge:amend` all point here. The phases it names (R3, R3.5, R4) are described in full below it in this file.

**Allowed while finalizing:** reading any file; writing the spec body, the JSON spec and the progress file; Glob and Grep to check references; running `forge` commands; spawning the cold reader and the spec reviewer; AskUserQuestion for what those two raise; deleting the state file.

**Not allowed:** any other command or agent; any change to the project's code; any implementation. This run writes spec documents only.

1. **Read `transcript.md` in full.** Its A-NNN index is what every citation in the spec resolves to.
2. **Work out the three typed tables from the transcript** (`## Global Invariants`, `## State Transitions`, `## Contracts`), as spec rules 19 to 21 below say: `[from A-NNN]` citations to answers the user gave, a sentinel row for an empty table, and no row that paraphrases the section's own prose.
3. **Write the spec body** to the spec path in one Write call, from the PHASE R3 template below: every Locked item quoted and cited; every other bullet cited via `[from A-NNN]` / `[derived from A-NNN]` / `[from survey/...]`. The body ends at `## Codebase References`.
4. **Run `forge appendix`.** It puts the whole transcript under the body as the appendix. Do not write the appendix yourself, here or later.
5. **Run the R3.4 cold read.** Everyone who wrote this spec sat through the interview, so its gaps are invisible to them. This step finds what a builder, who gets only the spec and the repository, would have to make up, while the user is still here to answer.

   a. **Size the spec.** Run `forge size` and show the user its `line`. It writes `{SESSION_DIR}/spec-size.json`. It is the measure trowel takes before it plans a build. Most real specs are over one builder's budget, and that alone is fine: the build is split into slices. The read figure counts every file under a directory the spec names, so a spec that names whole directories shows a very large number; do not present that as a problem.

   b. **Spawn the cold reader**, unless the size shows 10 or fewer requirements (then skip to d). Use `subagent_type: "forge:build-reader"`, or `subagent_type: "general-purpose"` with the full content of `{{PLUGIN_ROOT}}/agents/build-reader.md` as the prompt. Give it the spec path, the project root and the session directory, and nothing from the interview: no summary, no hints about what to look for. Pass no `model` parameter; its frontmatter decides. It writes `{SESSION_DIR}/cold-read.json`.

   c. **Check each finding before it reaches the user.** A reader's mistakes come back sounding as sure as its findings. For each one: confirm `spec_text` is in the spec, and for a finding about code open the file at the line given and confirm it shows what the finding says. Drop a finding that fails either check, and say in your response how many you dropped. Apply `stale_refs` to the spec directly; a corrected line number needs no question.

   d. **Turn what is left into decisions**, sorted by interview rule 4:
      - `code_mismatch` and `conflict`: always an individual question. Show the user the spec's words and what the code does, or the two statements that collide.
      - `guess`, `untestable`, `missing_failure`: an individual question when the options differ in what the user gets; otherwise a line in one block of defaults.
      - `not_buildable`: always an individual question, because a builder that is handed one spends fix rounds on it and then reports it unmet. Say what a builder cannot do about it, and offer: keep it as a manual step for a person (it moves, with its citation, to `## Manual Steps` and gets an `MS-NNN` ID in place of its own); rewrite it as something a build can check (ask what); or drop it.
      - `forced_sequence`: ask whether the order is required. Quote the text, name the requirements it binds, and say what it costs: a builder takes a total order to mean the work cannot be split or run in parallel, so the spec is built by one builder however large it is. Options: keep the order as written | keep only the dependencies that are real (you list them) | remove it.
      - **Size.** Ask about splitting the spec when the new-code measure is more than twice the budget (`new_times_budget` above 2 in `spec-size.json`, about 150 requirements), or when the spec is over budget and the user has just kept a forced sequence. Offer: split into several specs (propose the groups: user stories that share no files and do not depend on each other), which finalizes the first group in this run and lists the rest for later runs | keep one spec.

      Record every question and answer with `forge answer`, so the requirements that change have an answer to cite. Every question and default written here follows interview rule 4 (b) and (c): one decision per sentence, and each one looked up with `forge ledger` before it is sent. A cold-read default is as likely to collide with an interview answer as with the spec.

   e. **Write the spec again** (steps 1 to 4) when any answer changed it. If the first pass had a `conflict` or `code_mismatch` finding, run the cold reader once more on the new spec, and handle its findings the same way. Do not run it a third time: list whatever is still open in your closing message under "Known open points", so the user starts the build knowing them.

   Skip this step only for a spec with `spec_format_version` below v2.1, which also skips step 6.

6. **Run the R3.5 spec review** (`spec_format_version: v2.1` and later), as PHASE R3.5 below describes: `forge review-brief` for the mode and the model, the spec-reviewer, `forge review`, and on a block back to R2.
7. **Run the gate in code:** `forge validate --seal`, as PHASE R4 below describes. Fix every failure it lists and run it again until it prints `ok` true. That line is the result; your own check is not. On a pass, `--seal` writes a `sealed_by:` line into the spec's frontmatter: a hash of the spec as validated, which trowel checks before it builds. **Do not edit `spec.md` after this step**; any edit breaks the seal, and the fix is to run this step again.
8. **Write the JSON spec** (format below). For a MIGRATION, include `source_inventory` and `destination_naming_rule` in both the spec and the JSON.
9. **Write the progress file**, one line per user story marked [PENDING].
10. **Delete the state file.** Keep `transcript.md`: it is the working record, and `/forge:amend` continues it.
11. **Write the run's report.** Run `forge report`. It writes `{SESSION_DIR}/report.md` from what the commands recorded: where the time went by phase, how many questions were asked and how many came after the spec was written, what the reviewer found in each round, and how many earlier answers were replaced. Show the user its `summary` in one line and the path.
12. **Write the build handoff.** Run `forge handoff`. It prints the handoff as `text` and writes `{SESSION_DIR}/handoff.md`. It works out the `/trowel:build` and `/foundry:start` commands for this spec, with their flags, from the spec's size and from the earlier trowel and foundry runs in this repository, so the user can paste one into a new session. Show `text` to the user as the last thing before the promise, command blocks unchanged. You may correct a flag only from something the user said in this interview (the URL the app runs at, a cap they asked for), and say which answer it came from; add nothing else.
13. Output `<promise>SPEC FORGED</promise>`. It is unreachable until step 6 has passed and `forge validate` has printed `ok` true.
14. **Stop.** The handoff is the only next step you give: do not offer to implement, start a build, change code or run further commands. The spec is the deliverable; a builder builds it.

### REQUIREMENT CLASSIFICATION

Every requirement is Locked, Flexible or Informational; the PHASE R3 template and its verbatim-fidelity rules say how each is written. To sort them:

- The user said "must", "exactly", "require" → **Locked**: the user's words, or the description of the option they picked, in quotes with `[from A-NNN]`. If you cannot find a quote that states the decision, it is not Locked: make it Flexible or ask again. Never invent a quote.
- The user described the behaviour they want and left the approach open → **Flexible**.
- The user gave background → **Informational**. Every R1.5 research finding that is not a requirement also goes here, so the builder sees it.

A builder implements Locked exactly, uses judgement on Flexible, and reads Informational as context.

### BUILD ORDER

The spec's `## Build Order` section holds only dependencies the user or a source document stated, each cited, or the one line "None — no build order was requested; the builder plans its own." In a combined or grouped spec, write the dependencies between units exactly as the source and the user state them: "card 50 needs card 54" is a dependency; a list the source merely prints in some order is not. Do not write "in that order" over a whole list because the units were listed, numbered, or walked through in that order during the interview. If the source demands a strict total order, quote the sentence and cite it. A builder reads a total order as "this cannot be split or run in parallel", so an order nobody asked for costs the user a slower and less reliable build.

### JSON SPEC FORMAT

Write the JSON spec with this structure:
```json
{
  "feature": "FEATURE_NAME",
  "slug": "FEATURE_SLUG",
  "version": "1.0.0",
  "generated_by": "forge",
  "timestamp": "TIMESTAMP",
  "spec_type": "GREENFIELD | MIGRATION | BUG_FIX | REFACTOR",
  "survey": { "performed": true/false, "files": ["the survey files that were written"] },
  "user_stories": [{ "id": "US-001", "title": "...", "acceptance_criteria": ["AC-001: ...", "AC-002: ..."] }],
  "functional_requirements": [{ "id": "FR-001", "description": "...", "maps_to": ["US-001"] }],
  "nonfunctional_requirements": [{ "id": "NFR-001", "description": "..." }],
  "observable_truths": [{ "id": "OT-001", "domain": "...", "statement": "..." }],
  "build_order": [{ "item": "US-002", "needs_first": "US-001", "citation": "A-NNN" }],
  "codebase_references": ["file1.go", "file2.ts"]
}
```

---
