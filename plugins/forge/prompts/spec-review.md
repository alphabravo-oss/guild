
## Phase: spec review

An adversarial reviewer checks the spec against the transcript. This phase runs after the spec is written and the cold read is done, and before validation. It is for `spec_format_version: v2.1` and later; a v2.0 spec skips it, because that format does not require the typed tables the reviewer checks.

1. **Ask code what kind of review this is, and on which model:** `forge review-brief`. It prints:
   - `mode`: `full` for the first review of a spec, `recheck` after a round that blocked. For a re-check it writes `review-brief.json` (the last round's flags, the answers given since, and a diff of the spec since that round).
   - `model`: the model for this spawn, from forge's `model` option as it was read when the session started. When it is an empty string the option is unset: pass no `model` parameter at all (an empty `model` is a malformed spawn, not a default), and the reviewer runs on the session's model.
   - `spawn`: one line saying which of the two it is. Print that line in your response before you spawn; forge keeps no spawn log, so it is the record of the model the agent was asked for.

2. **Spawn the spec reviewer** via the Agent tool: `subagent_type: "forge:spec-reviewer"`, or `subagent_type: "general-purpose"` with the full content of `{{PLUGIN_ROOT}}/agents/spec-reviewer.md` as the prompt. Give it the session directory and the mode, and for a re-check the path of `review-brief.json`, and nothing more: it carries its own rubric, read order and output schema, and a second version of them in your prompt could disagree with the first. It writes `spec-review.json` in the session directory.

3. **Run `forge review`.** It checks the file, numbers the round, keeps a copy as `spec-review-N.json`, and prints one JSON line.
   - **`passed` true**: the spec review has passed. Go on to the gate in code, which is independent of this review and may still fail.
   - **`verdict` "pass" but `passed` false**: a re-check came back clean. It read only what changed, so the spec gets one more full pass before it is sealed: start this phase again from `forge review-brief`, which now says `full`. `forge validate --seal` refuses the spec until that pass is clean.
   - **`verdict` "block"**: `flags` holds every contradiction the reviewer found. Settle them as the next step says.
   - **`ok` false**: the file was refused, for its keys, a citation or a verdict that does not match its flags. Read `failures`, spawn the reviewer again if its output was malformed, and run `forge review` again.

4. **On a block, the user settles each flag**, because what to do about a contradiction is the user's decision, and a repair you chose yourself would be one more thing nobody agreed to. Print each flag's `ambiguity` text, return to the interview phase and ask the user about each flag via AskUserQuestion, recording every answer with `forge answer`. Ask about all of them before you touch the spec, so that it is rewritten once. Then write the spec again from the whole transcript, as the finalization sequence says from reading the transcript to `forge appendix`, and start this phase again from `forge review-brief`: the next review is a re-check, which judges the flags of this round and what changed since. Repeat until `forge review` prints `passed` true: a clean full pass, which is the first review when it finds nothing and otherwise the full pass that follows a clean re-check.

   Write the question for a flag under the interview rule "Ask only what only the user can answer" like any other, including its ledger lookup and its `"replaces"` entries: a repair can collide with an answer the flag did not mention, and the words an answer retires must not come back in the rewritten spec.
