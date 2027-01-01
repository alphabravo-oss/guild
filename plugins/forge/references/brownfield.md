# Forge brownfield (V3) pipeline

Read by `/forge:plan` only when the run plan switched the flow delta on (`--brownfield`, or the user asked for it). It replaces R0 and R2 of the standard pipeline and adds to R3 and R4. "V2" below means the standard pipeline in the command and the session prompt.


These overrides replace specific V2 phases with V3 equivalents. Phases not listed here (R1 SYNTHESIZE, R1.5 RESEARCH, R4 VALIDATE) run as the command and the session prompt document them.

**Why V3 exists, in one line:** end-state-first specs cause downstream teammates to fabricate plausible-sounding middle plumbing backward from the final feature. V3 replaces the end-state spec with a grounded flow graph plus a node-by-node confirmed delta — the attention anchor is the real system, not the imagined endpoint.

### R0 — V3 override: FLOW-MAP (replaces R0 SURVEY)

In brownfield mode, R0 produces a grounded flow graph instead of the four-agent codebase survey.

**Procedure:**

1. Spawn ONE `flow-mapper` agent (full content of `${CLAUDE_PLUGIN_ROOT}/../foundry/agents/flow-mapper.md` as prompt, or `subagent_type: "foundry:flow-mapper"` if registered).

   **Model for this spawn.** It comes from forge's `model` option, which code read when the session started. Use the `model` value the `forge init` line printed, or run `forge status` for it. When it is an empty string the option is unset: pass no `model` parameter at all (an empty `model` is a malformed spawn), and the agent's own frontmatter decides. Otherwise pass it as the `model` parameter. Before spawning, say which in your response (`spawning flow-mapper with model=<value>` or `spawning flow-mapper with no model parameter (option unset)`): forge keeps no spawn log, so that line is the record.

2. Input to flow-mapper:
   - `project_root`: the target codebase.
   - `scope_hint`: natural-language description of the subsystem the user's feature will touch. Derive from the feature name + any `--focus` dirs. If you cannot derive a tight scope, ask the user via AskUserQuestion before spawning.
   - `run_dir`: the Forge session's survey directory.
   - `depth_cap: 6`, `size_cap: 120` unless user-overridden.
3. Wait for flow-mapper to complete.
4. Flow-mapper writes `flow-graph.json` to the survey directory. Validate it opens and the `validation: "passed"` summary was returned. If `scope_exceeded: true`, ask the user to narrow the scope and re-run — do not proceed with an incomplete graph.

**Important:** the four V2 survey agents (architecture, data, surface, infra) do not run in V3 brownfield. Their output (codebase reality) is captured structurally by the flow graph.

### R1 — shared with V2

R1 SYNTHESIZE runs unchanged. It reads `flow-graph.json` (instead of the four survey files) and writes `reality.md`. The reality doc summarizes the flow graph's observations (node count, entry points, concerns logged by flow-mapper). Ecosystem orientation comes later in R1.5 RESEARCH.

### R1.5 — shared with V2

R1.5 RESEARCH runs unchanged. Same targeted stale-knowledge invalidation.

### R2 — V3 override: FLOW-INTERVIEW (replaces V2 free-form interview)

In brownfield mode, R2 is conducted **in the main Claude thread** (this session) — NOT by a spawned subagent. Subagents cannot call `AskUserQuestion`, which makes interactive node-by-node confirmation impossible from a subagent runtime. You (the main thread) have `AskUserQuestion` and will use it.

The methodology is documented in `${CLAUDE_PLUGIN_ROOT}/references/flow-interview.md` as a reference. Read it once if you need the full procedure. The executable steps are below.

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

   e. Record the Q and A verbatim with `forge answer` (interview rule 8), which writes them to `transcript.md` in the A-NNN / Q-NNN convention.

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

7. **Transcript discipline.** After each `AskUserQuestion` returns, record the Q + answer verbatim with `forge answer` (interview rule 8), which writes `{session_dir}/transcript.md` in the existing Forge A-NNN / Q-NNN convention. Never paraphrase; never batch.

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

**CRITICAL: no subagent for R2.** If you catch yourself about to spawn an agent to run the interview, STOP. That is the failure mode we are specifically avoiding. Subagents have no `AskUserQuestion`. The `flow-interviewer.md` file is a methodology reference; you execute the methodology yourself.

**If the user asks to fast-forward (batch-confirm remaining hops):** offer a single `AskUserQuestion` showing all remaining proposed hops as one block, with options `confirm all` / `pick specific hops to review`. Log the override in `concerns.md` so we know they skipped node-by-node.

**If you cannot reach the user** (e.g., non-interactive runtime — `claude --print` with no stdin, CI pipeline, stdin redirected from nowhere): abort R2 with an explicit error rather than making forced decisions. V3 brownfield requires interactivity. The error message should tell the user to re-run in an interactive session OR to run without `--brownfield`.

**V2-specific R2 rules that still apply in brownfield:**
- VERBATIM TRANSCRIPT: every question and answer goes to `transcript.md` through `forge answer`. Format continues A-NNN / Q-NNN.
- ARCHITECTURAL PLACEMENT DETECTION: when the user's answer describes where code lives (not just what it does), tag the A-NNN with `[ARCH_INVARIANT]`. These become `## Global Invariants` entries in the compatibility spec.md emitted in R3. (Flow-delta's grounding makes placement rules LESS critical than in V2 — since every new node has a declared file — but they still help.)
- spec_type classification: still record as GREENFIELD | MIGRATION | BUG_FIX | REFACTOR in `state.md`. Brownfield-mode is orthogonal to spec_type — a brownfield run can still be a MIGRATION.
- MIGRATION duties (the session prompt, "IF spec_type IS MIGRATION"): source inventory and destination naming rule still required for MIGRATION spec_type. Flow-delta carries coverage_list on each packet for the same purpose.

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
   - `## Appendix: Interview Transcript`: not written by you. Run `forge appendix` after writing the body; it attaches transcript.md (same as V2).
3. Write both `spec.md` and `flow-delta.json` to the session output directory.
4. Write the JSON spec with a new top-level field `flow_delta_path` pointing to `flow-delta.json`. Foundry will use this to detect V3 mode.
5. Run the deterministic gate: `forge validate --seal` — if the script reports failures specific to V3 idioms it doesn't understand yet, log them to `concerns.md` and proceed (V3-aware validator is future work).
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
