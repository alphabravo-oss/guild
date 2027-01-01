
## PHASE R3.5: SPEC REVIEW — Adversarial Review Against the Transcript

Runs after the spec is written and the cold read is done (FINALIZATION SEQUENCE steps 3 to 5) and before the R4 gate (step 7). Only for `spec_format_version: v2.1` and later; a v2.0 spec skips it.

1. **Ask code what kind of review this is, and on which model:** `forge review-brief`. It prints:
   - `mode`: `full` for the first review of a spec, `recheck` after a round that blocked. For a re-check it writes `review-brief.json` (the last round's flags, the answers given since, and a diff of the spec since that round).
   - `model`: the model for this spawn, from forge's `model` option as it was read when the session started. When it is an empty string the option is unset: pass **no** `model` parameter at all (an empty `model` is a malformed spawn, not a default), and the reviewer runs on the session's model.
   - `spawn`: one line saying which of the two it is. Print that line in your response before you spawn; forge keeps no spawn log, so it is the record of the model the agent was asked for.

2. **Spawn the spec reviewer** via the Agent tool: `subagent_type: "forge:spec-reviewer"`, or `subagent_type: "general-purpose"` with the full content of `{{PLUGIN_ROOT}}/agents/spec-reviewer.md` as the prompt. Give it the session directory and the mode, and for a re-check the path of `review-brief.json`. It carries its own rubric, read order and output schema; do not restate them to it. It writes `{SESSION_DIR}/spec-review.json`.

3. **Run `forge review`.** It checks the file, numbers the round, keeps a copy as `spec-review-N.json`, and prints one JSON line.
   - **`passed` true**: R3.5 passes. Go on to step 7 of the sequence. R4 is an independent gate and may still fail.
   - **`verdict` "pass" but `passed` false**: a re-check came back clean. It read only what changed, so the spec gets one more full pass before it is sealed: go back to step 1 here, which now says `full`. `forge validate --seal` refuses the spec until that pass is clean.
   - **`verdict` "block"**: `flags` holds every contradiction the reviewer found. See step 4.
   - **`ok` false**: the file was refused (schema, citation, or `reviewer_order_violation`). Read `failures`, spawn the reviewer again if its output was malformed, and run `forge review` again.

4. **On a block, the user resolves; you do not.** Print each flag's `ambiguity` text, return to R2 INTERVIEW and ask the user about each flag via AskUserQuestion, recording every answer with `forge answer`. Ask about all of them before you touch the spec, then write the spec again from the whole transcript once (sequence steps 1 to 4), and run R3.5 again from step 1 here: the next review is a re-check, which judges the flags of this round and what changed since, not the whole spec again. Repeat until `forge review` prints `passed` true: a clean full pass, which is the first review when it finds nothing and otherwise the full pass that follows a clean re-check.

   The question for a flag is written under R2 rule 4 like any other: its options are looked up with `forge ledger` before they are sent, so a repair does not collide with an answer the flag did not mention. Each answer that settles a flag carries a `"replaces"` entry for the words it retires, and the rewritten spec no longer contains those words.

`<promise>SPEC FORGED</promise>` is unreachable until R3.5 has passed and `forge validate` has printed `ok` true.
