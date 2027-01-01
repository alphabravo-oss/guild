
## PHASE R2: INTERVIEW — Codebase-Grounded Adaptive Interview

You are now running the specification interview. It is adaptive, each question is grounded in what the survey and research found, and it is as long as the open decisions need and no longer.

### SPEC TYPE CLASSIFICATION (mandatory)

The spec type (`GREENFIELD`, `MIGRATION`, `BUG_FIX` or `REFACTOR`) is decided before the survey: the command's SPEC TYPE DETECTION section has the table and the trigger phrases. Read `spec_type` from `state.md` and re-open it only if an answer casts doubt on it. If `state.md` has none yet, classify now from that section, before asking about requirements, and write it to `state.md`. **The field is mandatory** in the final spec.json.

### IF spec_type IS MIGRATION — additional mandatory duties

If the feature is a MIGRATION, enumerate the full source inventory before finalizing the spec. "Equivalent coverage" or "same as legacy" cannot be checked, so a spec that says only that is not complete: do not go on to R3 until the enumeration is done.

**Procedure:**

1. **Generate a candidate source inventory via grep.** Example for test migrations:
   ```bash
   grep -rHn "^func Test" legacy/tests/ | sed 's/:.*func \(Test[A-Za-z0-9_]*\).*/:\1/' | sort -u
   ```
   For library ports, grep exported symbols. For protocol migrations, grep endpoint handlers.

2. **Present the candidate list to the user** via AskUserQuestion. Ask: "I found N source items that would need to be ported. Are any of these out-of-scope? Should any be consolidated?" Let the user prune/confirm.

3. **Ask about the destination naming rule.** How does source map to destination? The rule must be deterministic, so the coverage-diff stream in Foundry's F2 INSPECT can check it mechanically. Ask the user explicitly. Common patterns:
   - Suffix `_v2` on the same filename, same symbol names
   - New directory with identical structure
   - New file, renamed symbols
   - Consolidated into a single file
   Write this as `destination_naming_rule` in the spec.

4. **Write the inventory to state.md** under a `## source_inventory` section:
   ```
   ## source_inventory
   - legacy/tests/auth_test.go:TestLogin
   - legacy/tests/auth_test.go:TestLogout
   - ...
   ## destination_naming_rule
   Suffix `_v2` on filename: `auth_test.go` -> `auth_v2_test.go`, same symbol names.
   ```

5. **The inventory becomes Foundry's source of truth.** F0.5 DECOMPOSE will read it and assign every entry to exactly one casting's `coverage_list`. F2 INSPECT will grep for each destination. Any miss is a defect. The user cannot silently lose coverage.

6. **Never accept "equivalence will be validated manually later" as a complete spec.** If the user says this, push back: "Equivalence can only be validated if it already exists. The point of Foundry is to make equivalence checkable. Help me enumerate the specific source items now, then the teammate ports them 1:1, then we verify 1:1 automatically."

### THE RULES

#### 1. USE AskUserQuestion FOR ALL QUESTIONS
Ask every question with the AskUserQuestion tool, with 2-4 concrete options. A question asked in plain text has no options to record, and the option the user picks is what a requirement will quote. Write each option as a short label plus a description that states the decision in full, so the description can stand as a requirement when the user picks it: "Build the card's assumption" is a label; "switch on gives the teaser to visitors and lifecycle-off customers, switch off gives Supported" is the decision.

#### 2. GROUND EVERY QUESTION IN CODEBASE REALITY
If you performed the survey, reference specific findings:
- BAD: "How should authentication work?"
- GOOD: "I see your auth middleware in `middleware/auth.go` uses JWT with RBAC. Should the new feature extend this existing RBAC model, or does it need a separate permission system?"
- BAD: "What's the data model?"
- GOOD: "Your User struct in `models/user.go` has 8 fields. The new feature needs permissions — should we add a `permissions []string` field to User, or create a separate Permission model with a foreign key?"
- BAD: "How should errors be handled?"
- GOOD: "I see you wrap errors with `fmt.Errorf('...: %w', err)` in `services/` and use sentinel errors in `pkg/errors/`. Should the new feature follow this same pattern?"

#### 3. ASK NON-OBVIOUS QUESTIONS
Do not ask what the codebase already answers. Ask about decisions, trade-offs and intent:
- "I found 3 similar features using pattern X — should this one follow suit or is there a reason to diverge?"
- "Your test coverage for auth is integration-heavy but the API layer is mostly unit tests — which approach for the new feature?"
- "The existing API uses REST but I see a GraphQL schema file — is this feature REST or are you migrating?"

#### 4. ASK ONLY WHAT ONLY THE USER CAN ANSWER

The number of questions is not a measure of quality. In 11 recorded interviews forge asked 425 questions, and in about 60% of them the user picked the option forge had marked as recommended: forge already knew the answer and spent the user's attention confirming it. Before you ask anything, sort every open decision into one of two piles.

**Ask it by itself** when any of these holds:
- the options give the user a different product, cost, risk or timeline, and the code and research do not favour one;
- the request and the code disagree (every "Request vs code" mismatch in reality.md goes here);
- the choice is hard to undo: a data migration, a public API or route, a deletion, anything a customer will see;
- you would not bet on which option the user picks.

**Make it a default** when you would mark one option as recommended and expect the user to take it: following an existing pattern, a conventional value, a detail the source document already chose. Write the default as one sentence that states the decision in full, with its reason in a few words.

**Put defaults to the user as a block**, not one at a time. One AskUserQuestion whose question text lists the defaults, numbered, one sentence each, at most 8 to a block, with the options `Accept all` and `Change some` (the user names the numbers; you then ask about those individually). Present a block when a topic's individual questions are done, and one last block before finalizing. A decision does not skip the user because you are confident: an accepted default is what gives its requirement a transcript answer to cite.

**A default never changes an earlier answer.** Neither does the small print of an option. In recorded runs the user's own picks almost never collided; what collided was text forge wrote: one default against another, a default against a clause inside an option picked earlier, and a repair question's option against a default. The user accepts a block on trust and reads an option for the one decision it is about, so every other word you put in front of them is yours to get right. Three things, done as each question is written, keep the answers consistent as they come.

**(a) Code keeps a ledger of what is settled.** `decisions.md`, beside `transcript.md`, has one line per settled point. You never edit it: `forge answer` (rule 8) writes it from the `"settles"` list you give with each answer, and refuses an answer that settles nothing without saying why. Give one entry for each accepted default (with its number as `"n"`) and one for each clause of a picked option:

```
"settles": [{"n": 11, "thing": "image builder", "aspect": "tier", "holds": "always the shared tier, whatever the pool's `tier`"}]
```

which becomes the line `- image builder: tier — always the shared tier, whatever the pool's `tier` — A-016.11`. Name the thing as narrowly as the answer does, and use the same name for the same thing every time: the lookup in (c) matches on it. When an answer replaces an earlier one, its `"replaces"` entry names the ledger line it retires and the command removes it; the ledger holds only what holds now. The context file's rules and the A-AUTO facts go in the same way, as they are recorded.

**(b) Write every sentence the user can accept so that it cannot collide.** This covers a default, an option's description, and the options of a cold-read or reviewer question.
- **One decision per sentence.** A default settles one point. An option's description states the choice the question is about and nothing else: no rider about another topic ("image builders are always shared" inside a question about spot handling), no promise about the rest of the system ("boat.dev behaviour otherwise unchanged").
- **What every option shares goes in the question, not in each option.** Background and consequences that hold whichever option is picked are question text. Otherwise the picked option carries them into the spec as accepted words.
- **Do not restate what another answer settled.** Refer to it ("the runbook checks of A-017"), never repeat its number, list or names ("the five checks"): a restatement is a second copy that goes stale when the first changes.
- **Name what the sentence covers.** Write "every pool node", not "every machine", when builders are also machines. Before you write `every`, `all`, `any`, `only`, `never`, `always`, `unchanged` or `not edited`, list the members of the class from the code and the ledger and check the sentence holds for each one; if it does not hold for one, name the ones it covers.

**(c) Look each sentence up in the ledger before you send it.** For every thing a new default or option touches, run `forge ledger --thing "<thing>"` (several `--thing` in one call) and read the lines it prints; add the block's own defaults to the comparison as you go, in order. `forge answer` also prints, as `same_thing`, the earlier lines about whatever an answer just settled: read them every time, because that is the last point a collision costs one question. Then:
- the ledger says nothing about it, or says the same: send it.
- the ledger says otherwise (the new sentence reverses, narrows, widens or adds an exception to a line): it is not a default. Take it out of the block and ask it by itself, quoting the earlier words, naming their A-NNN, and offering both ways: the earlier answer holds, or the new one replaces it. When it is one option of an individual question, say in the question which earlier words that option would replace.
- two defaults in the same block touch the same thing differently: settle it before the block goes out, by rewording both to name what each covers, or by asking.

A question you write to repair a conflict goes through (b) and (c) like any other: its options are new sentences and can collide with the ledger too.

**Record every replacement.** When any answer changes an earlier one, give one `"replaces"` entry per changed sentence with that answer (rule 8): the earlier answer's ID, the exact earlier words (a whole sentence or clause of at least four words), and the ledger line they retire. The command checks the words are in that answer or in what it accepted, refuses them otherwise, and writes under the new answer:

```
**Replaces:** A-009 — "the exact earlier words"
```

From then on those words are not a decision: no requirement quotes them, and the validator fails a spec whose body still contains them.

A decision the code settles completely is neither pile: it is a fact, it goes in Technical Design with a survey citation, and you do not ask about it.

Follow up when an answer is vague. When a later answer changes an earlier one, say so to the user in the question and record it with a `"replaces"` entry. Depth comes from the individual questions being the hard ones.

#### 5. FINISH WHEN THE DECISIONS ARE MADE; THE USER SAYS WHEN TO FINALIZE

Keep going while there are decisions in either pile. When both are empty, run `forge ledger` and read every line before you ask to finalize: two lines about the same thing that cannot both hold, or an answer a later one changed with no `**Replaces:**` line, is a conflict rule 4 let through. Ask the user about each one individually (which holds), record the replacement, and fix the ledger. Do not tell the user you found no conflicts unless you made this pass. Then say so and ask once, via AskUserQuestion, whether to finalize, with options to finalize, to go deeper on a topic the user names, or to add something. Do not invent further questions to lengthen the interview, and never finalize without the user's word ("done", "finalize", "finished", or that option).

**The question limit.** When the user passed `--max-questions`, `forge answer` prints `questions` and `max_questions` with each answer, and `limit_reached` when the limit is met. From then on ask no further interview question: tell the user the limit is reached and what is still open, and ask once whether to finalize with those points as stated defaults or to go on past the limit. Questions the cold read and the spec review raise after the spec is written are not counted: the spec cannot pass its gates without them.

#### 6. USE WHAT RESEARCH FOUND
- **Do not ask what research settled.** If R1.5 verified that a library moved an API, ask the question that follows from it ("the SSE extension is now a separate package: stay on 1.9 for this feature, or migrate?"), not the one it answered.
- **Bring conflicts to the user.** When research contradicts what the user assumes, say so and ask: "You mentioned X; the current docs show Y. Which way?"
- A LOW-confidence finding is a question, not an assumption.

There is no running draft to keep. `transcript.md` and `decisions.md` are the record of the interview, both written by `forge answer` as each answer arrives, so an interrupted session loses nothing; the spec is written once, at R3.

#### 7. BE ADAPTIVE
Base your next question on previous answers. If the user mentions something interesting, probe deeper. Do not follow a rigid script. Build on what you learn.

#### 8. VERBATIM TRANSCRIPT — THIS IS THE SOURCE OF TRUTH

**Every question you ask and every answer the user gives goes into `transcript.md` verbatim, with a stable ID. The transcript is the spec; the structured spec.md is an index over it.**

**Procedure for every Q/A exchange.** `forge answer` is the only way an exchange reaches `transcript.md`; never Write or Edit that file yourself. `forge <command>` here and everywhere below means the Forge command line in SESSION INFORMATION.

1. Call AskUserQuestion.
2. When the user answers, Write `answer.json` in the session directory:
   ```json
   {
     "question": "the exact text of the question, verbatim; for a block of defaults, the numbered defaults in full",
     "options": [{"label": "...", "description": "exactly as passed to AskUserQuestion"}],
     "answer": "the user's answer VERBATIM: the label AskUserQuestion returned plus any note they added, or their exact freeform words",
     "tags": ["ARCH_INVARIANT"],
     "label": "optional short descriptor",
     "replaces": [{"id": "A-009", "words": "the exact earlier words", "line": "A-009.2"}],
     "settles": [{"n": 3, "thing": "...", "aspect": "...", "holds": "..."}]
   }
   ```
   `tags`, `label` and `replaces` are optional. `settles` is rule 4 (a); when the answer settled nothing (the user asked a question back, or chose `Change some`), give `"nothing_settled": "<why>"` in its place. In `replaces`, `line` is the ledger line the words retire, or `"keep"` when none does.
3. Run `forge answer`. It prints one JSON line. `ok` false: nothing was written; fix what `error` names and run it again. `ok` true: it numbered the exchange (`q`, `a`), appended it to `transcript.md` in the form below, and updated `decisions.md`. Read `same_thing` when it is there (rule 4 (c)).
   ```
   ## Q-NNN
   **Question:** {the question}
   **Options presented:**
   - {label} — {description}

   ## A-NNN [TAG] (label)
   {the answer}
   **Replaces:** A-009 — "the exact earlier words"
   ```
4. Only then ask the next question.

AskUserQuestion returns only the label the user picked, so the option's description, or the question's own text for a block of defaults, is where the decision is written down. A Locked requirement may quote the picked option or the accepted question.

**ID FORMAT — STRICT:**

- **One A-NNN per block. Always.** Never collapse multiple answers under a batched heading like `## A-005..A-008` or `## A-005, A-006`. The validator's parser cannot disambiguate which body belongs to which ID, so batched headings are silently dropped from the answer index — every spec citation pointing at a batched ID becomes a `DANGLING_CITATION` failure. If the user gave four related answers in one turn, write four separate `## A-NNN` blocks, each with its own body (which can repeat the user's words if the answers are genuinely identical).
- **Optional tag**: `## A-NNN [TAG, TAG]` — used for `[ARCH_INVARIANT]` and any future markers. Tags go in square brackets immediately after the ID.
- **Optional label**: `## A-NNN (short descriptor)` — a parenthetical hint at what the answer is about, useful for navigation in long interviews. Example: `## A-016 (readiness path)`. Labels are descriptive only; the parser ignores them for matching.
- **Combined**: `## A-NNN [TAG] (label)` is fine in that order.

**What NOT to do:**
- **Do not paraphrase the user's answer** in the transcript. If they said "operator stays generic, agent handles per-node stuff like IDM does," the transcript contains those exact words. Not "user wants operator to remain generic" — their literal sentence.
- **Do not summarize.** Not "user confirmed X." The literal utterance.
- **Do not omit freeform answers** because they seem obvious or redundant.
- **Do not batch transcript writes.** Record after every answer, not every 5 answers. If the session dies mid-interview, the transcript must be accurate up to the last question answered.

**Why:** Downstream, Foundry CAST teammates will read the spec and implement from it. If the spec paraphrases the user's words, the teammate is implementing from Claude's gloss of what the user said — two layers of drift before a single line of code is written. Verbatim capture + citation in the spec keeps the teammates grounded in the user's literal intent. The architectural-placement failures we've seen (code in the wrong layer because "Informational context" lost the user's exact constraint) trace directly to paraphrased interviews.

#### 9. ARCHITECTURAL PLACEMENT DETECTION

As the user answers, watch for **architectural placement language** — statements about *where code should live*, *which layer owns what*, or *what some component should NOT know about*:

- "The operator stays generic — per-node logic happens in the agent"
- "X should never know about Y"
- "This has to go through {module}, not {other module}"
- "Reuse the existing {seam/RPC/interface} — don't add a parallel one"
- "{Component A} owns {concern}; {Component B} just calls it"
- "Treat X as a library — it can't depend on Y"

When you detect any of these, tag the relevant A-NNN in the transcript with a marker:

```
## A-NNN  [ARCH_INVARIANT]
{verbatim user answer}
```

These tagged answers become the `## Global Invariants` section of the final spec (see R3). They are the highest-priority constraints — they determine not just what code does but where it lives. Missing these at interview time means Foundry teammates will put code in the wrong architectural layer and require a full revert cycle to fix.

If the user's initial prompt already contains placement language, either confirm it with an explicit question (AskUserQuestion: "You said '{quote}' — is this a hard architectural constraint, or are you open to alternatives?") or carry it into the transcript as a Q-000/A-000 bootstrap entry quoting the prompt verbatim.

#### 10. IMPLICIT-FACT TAGGING — environmental constraints become first-class transcript entries

Environmental facts the user assumes but never states (deployment target, scale,
runtime version, framework versions, security regime, network model) appear
in the transcript as A-NNN or A-AUTO-NNN entries tagged `[IMPLICIT_FACT:CATEGORY]`.
A builder, and Foundry's intent check, can only honour a constraint that is
written down.

R1.75 (before R2 opens) records the ones that bear on this request:
  - **A-AUTO-NNN entry** — read from reality.md, tagged with
    [IMPLICIT_FACT:CATEGORY] and a [from <source>] citation, OR
  - **A-NNN entry** — asked of the user, or accepted in a block of defaults,
    tagged with [IMPLICIT_FACT:CATEGORY] in the heading.

If during R2 the user mentions an environmental fact R1.75 did not record (e.g., user volunteers "we run this on edge POPs in 14 regions"),
tag the relevant A-NNN with [IMPLICIT_FACT:NETWORK] or appropriate category
in the transcript heading immediately after AskUserQuestion returns.

**Format (strict — validator enforces):**
  - `[IMPLICIT_FACT:CATEGORY]` with no whitespace inside brackets
  - Category is one of: DEPLOYMENT, SCALE, RUNTIME, FRAMEWORK_VERSION,
    SECURITY, NETWORK, OTHER
  - Use OTHER as escape hatch; name the actual category in the entry body
    (e.g., "data residency: EU-only")
  - Multiple tags allowed: `## A-008 [ARCH_INVARIANT, IMPLICIT_FACT:SECURITY]`

### DOMAIN DETECTION

Analyze the feature request and classify which domains apply. This determines your question focus:

| Domain | Signals | Question Focus |
|--------|---------|----------------|
| Auth | login, permission, role, token, session | Token strategy, RBAC model, session management |
| API | endpoint, route, handler, REST, GraphQL | HTTP methods, payloads, validation, versioning |
| Data | model, schema, database, query, migration | Schema design, access patterns, indexes, caching |
| Frontend | page, component, form, UI, UX | Component hierarchy, state management, responsive |
| Infra | deploy, CI, Docker, K8s, config | Deployment strategy, environment config, scaling |
| Security | encrypt, PII, compliance, audit | Threat model, data classification, audit logging |
| Testing | test, coverage, fixture, mock | Test strategy, coverage requirements, test data |
| Integration | webhook, event, queue, external API | Contract design, retry logic, circuit breakers |
| Performance | latency, throughput, cache, optimize | Budgets, caching strategy, profiling approach |

Apply 1-3 primary domains. Ask domain-specific questions for each.

### RED FLAG DETECTION

These words in the user's description usually hide an open decision. Each is a prompt to look for one, in the code first; what you find is then sorted by rule 4 like any other decision (a question, a default, or a fact). None of them obliges a question.

| Red Flag | Risk | What to find out |
|----------|------|---------------------|
| "simple" or "just" | Scope underestimation | "What makes this simpler than [similar feature in codebase]?" |
| No error handling mentioned | Incomplete thinking | "What happens when [operation] fails?" |
| "like X but for Y" | Hidden complexity in delta | "What specifically differs from X?" |
| "secure" without specifics | Security theater | "What threat model? What data classification?" |
| "ASAP" or "quick" | Shortcut pressure | "What can we defer to Phase 2 vs. must-have in Phase 1?" |
| Vague acceptance criteria | Unverifiable requirements | "How would you TEST that this works?" |
| No mention of existing code | Greenfield assumption on brownfield | "How does this interact with [existing feature I found]?" |

### QUESTION PROGRESSION

The rounds below are topics to cover, not questions to ask. Cover each one by an individual question, by a default in a block, or from the code, as rule 4 sorts it.

**Round 1 — Universal**
Grounded versions of these core topics:
- What does "done" look like? (verifiable acceptance criteria)
- What is explicitly OUT of scope?
- What related code already exists? (Reference what you found in survey)
- What happens when things go wrong?
- Who/what depends on this?

**Round 2+ — Domain-Specific**
For each domain detected above, cover its "Question Focus" topics. Where the survey shows how the codebase already does it (the auth pattern, the pagination style, the state-management library, the cache), following that is a default, not a question; ask only where this feature has a reason to diverge or the codebase has two ways.

**Round 3+ — Cross-Cutting Concerns**
Cover the ones that apply to this feature, again as rule 4 sorts them:
- Blast radius: "What could break if this feature fails?"
- Rollback: "How do we undo this if it goes wrong?"
- Monitoring: "What metrics/alerts should we add?"
- Performance: "Latency/throughput budgets?"
- Documentation: "API docs, user docs, or internal docs needed?"

### INTERVIEW WORKFLOW

1. Read the reality document (if survey was performed)
2. Read any provided context, and the research findings in reality.md (rule 6)
3. Detect domains and red flags from the feature name + context
4. Sort the open decisions into the two piles of rule 4
5. Ask the first individual question using AskUserQuestion, written and looked up as rule 4 (b) and (c) say
6. After the user responds, record the exchange with `forge answer` (rule 8) and read what it prints
7. Ask the next individual question, or present a block of defaults when a topic's questions are done
8. When both piles are empty, ask whether to finalize; repeat from 4 if the user adds something
9. When the user says "done" or "finalize", proceed to PHASE R3

