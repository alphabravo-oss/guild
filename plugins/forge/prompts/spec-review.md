
## PHASE R3.5: SPEC REVIEW — Adversarial Ambiguity Review (PROBE-01)

Runs after the draft spec is written and the cold read is done (FINALIZATION
SEQUENCE steps 4 and 4.2) and before the R4 gate (step 5). Only for
`spec_format_version: v2.1`+ specs; a v2.0 spec skips it.

1. **Ask code what kind of review this is:** `forge review-brief`. It prints
   `mode`: `full` for the first review of a spec, `recheck` after a round
   that blocked. For a re-check it writes `review-brief.json` (the last
   round's flags, the answers given since, and a diff of the spec since that
   round).

2. **Spawn the spec-reviewer agent** (`plugins/forge/agents/spec-reviewer.md`,
   `id: PROBE-01`) via the Agent tool. Give it the session directory and the
   mode, and for a re-check the path of `review-brief.json`. It carries its
   own rubric, read order and output schema; do not restate them to it. This
   prompt names no model for the spawn: resolve it as FINALIZATION SEQUENCE
   step 4.5 of `plan.md` says. The agent writes
   `{SESSION_DIR}/spec-review.json`.

3. **Run `forge review`.** It checks the file, numbers the round, keeps a
   copy as `spec-review-N.json`, and prints one JSON line.
   - **`passed` true**: R3.5 passes. Go on to step 5. R4 is an independent
     gate and may still fail.
   - **`verdict` "pass" but `passed` false**: a re-check came back clean. It
     read only what changed, so the spec gets one more full pass before it is
     sealed: go back to step 1, which now says `full`. `forge validate --seal`
     refuses the spec until that pass is clean.
   - **`verdict` "block"**: `flags` holds every contradiction
     the reviewer found. See step 4.
   - **`ok` false**: the file was refused (schema, citation, or
     `reviewer_order_violation`). Read `failures`, spawn the reviewer again
     if its output was malformed, and run `forge review` again.

4. **On block, the user resolves; you do not.** Print each flag's `ambiguity`
   text, return to R2 INTERVIEW and ask the user about each flag via
   AskUserQuestion, recording every answer with `forge answer`. Ask about all
   of them before you touch the spec, then regenerate the spec from the whole
   transcript once, and run R3.5 again from step 1: the next review is a
   re-check, which judges the flags of this round and what changed since,
   not the whole spec again. Repeat until `forge review` prints `passed`
   true: a clean full pass, which is the first review when it finds nothing
   and otherwise the full pass that follows a clean re-check.

   The question for a flag is written under R2 rule 4 like any other: its
   options are looked up with `forge ledger` before they are sent, so a
   repair does not collide with an answer the flag did not mention. Each
   answer that settles a flag carries a `"replaces"` entry for the words it
   retires, and the regenerated spec no longer contains those words.

`<promise>SPEC FORGED</promise>` is unreachable until R3.5 has passed and
`forge validate` has printed `ok` true.

