
## Phase: interview

This is the specification interview. It is adaptive, each question is grounded in what the survey and research found, and it is as long as the open decisions need and no longer.

### Spec type classification

The spec type (`GREENFIELD`, `MIGRATION`, `BUG_FIX` or `REFACTOR`) is decided before the survey: the command's "Spec type detection" section has the table and the trigger phrases. Read `spec_type` from `state.md` and re-open it only if an answer casts doubt on it. When an answer shows it was wrong, correct `spec_type` in `state.md` and tell the user, because the type changes what the spec has to hold. If `state.md` has none yet, classify now from that section, before asking about requirements, and write it to `state.md`. The field has to be filled there, because code copies it into the `spec.json` it writes beside the spec when the gate passes.

### If spec_type is MIGRATION

A migration has extra duties. Enumerate the full source inventory before you leave the interview for the spec phase: "equivalent coverage" or "same as legacy" cannot be checked, so a spec that says only that is not complete.

1. **Generate a candidate source inventory with grep.** A search finds the items nobody remembers to mention. Example for test migrations:
   ```bash
   grep -rHn "^func Test" legacy/tests/ | sed 's/:.*func \(Test[A-Za-z0-9_]*\).*/:\1/' | sort -u
   ```
   For library ports, grep exported symbols. For protocol migrations, grep endpoint handlers.

2. **Present the candidate list to the user** with AskUserQuestion, because only the user knows what may be left behind. Ask: "I found N source items that would need to be ported. Are any of these out of scope? Should any be consolidated?" Let the user prune and confirm.

3. **Ask for the destination naming rule.** How does source map to destination? The rule has to be deterministic, so that a check can work out each destination from its source without judgement. Common patterns:
   - Suffix `_v2` on the same filename, same symbol names
   - New directory with identical structure
   - New file, renamed symbols
   - Consolidated into a single file

4. **Write both to `state.md`**, where the spec phase takes them from:
   ```
   ## source_inventory
   - legacy/tests/auth_test.go:TestLogin
   - legacy/tests/auth_test.go:TestLogout
   - ...
   ## destination_naming_rule
   Suffix `_v2` on filename: `auth_test.go` -> `auth_v2_test.go`, same symbol names.
   ```

5. **Make the inventory complete, because the build is measured against it.** A builder assigns every entry to one piece of work, and a check then looks for each destination and reports any that is missing. An item left out of the inventory is lost without anyone being told.

6. **Push back when the user wants to validate equivalence by hand later.** Say: "Equivalence can only be validated against a list that already exists. Help me enumerate the specific source items now; then the builder ports them 1:1, and the 1:1 match is checked automatically."

### The rules

#### 1. Use AskUserQuestion for all questions

Ask every question with the AskUserQuestion tool, with the 2-4 concrete options it takes. A question asked in plain text has no options to record, and the option the user picks is what a requirement will quote. Write each option as a short label plus a description that states the decision in full, so the description can stand as a requirement when the user picks it: "Build the card's assumption" is a label; "switch on gives the teaser to visitors and lifecycle-off customers, switch off gives Supported" is the decision.

When you recommend one of the options, list it first and end its label with `(Recommended)`. The user sees which way you lean, and `forge answer` reads that ending to record whether they took the recommendation.

#### 2. Ground every question in codebase reality

If a survey ran, reference its specific findings, because a user can decide quickly between two things they recognise and has to guess at an abstract question:
- Too general: "How should authentication work?"
- Grounded: "I see your auth middleware in `middleware/auth.go` uses JWT with RBAC. Should the new feature extend this existing RBAC model, or does it need a separate permission system?"
- Too general: "What's the data model?"
- Grounded: "Your User struct in `models/user.go` has 8 fields. The new feature needs permissions — should we add a `permissions []string` field to User, or create a separate Permission model with a foreign key?"
- Too general: "How should errors be handled?"
- Grounded: "I see you wrap errors with `fmt.Errorf('...: %w', err)` in `services/` and use sentinel errors in `pkg/errors/`. Should the new feature follow this same pattern?"

#### 3. Ask non-obvious questions

Ask about decisions, trade-offs and intent; what the codebase already answers, read there, so the user's attention goes to what only they know:
- "I found 3 similar features using pattern X — should this one follow suit or is there a reason to diverge?"
- "Your test coverage for auth is integration-heavy but the API layer is mostly unit tests — which approach for the new feature?"
- "The existing API uses REST but I see a GraphQL schema file — is this feature REST or are you migrating?"

#### 4. Ask only what only the user can answer

The number of questions is not a measure of quality. In 11 recorded interviews forge asked 425 questions, and in about 60% of them the user picked the option forge had marked as recommended: forge already knew the answer and spent the user's attention confirming it. Before you ask anything, sort every open decision into one of two piles.

**Ask it by itself** when any of these holds:
- the options give the user a different product, cost, risk or timeline, and the code and research do not favour one;
- the request and the code disagree (every "Request vs code" mismatch in `reality.md` goes here);
- the new work depends on a foundation issue listed in `reality.md`. Offer two options: fix it here, or treat it as separate work. Settling it silently in the spec would either add work the user did not ask for or build on code that does not work. An issue the user chooses to fix here becomes a requirement in the spec, to be met before the work that builds on it;
- the choice is hard to undo: a data migration, a public API or route, a deletion, anything a customer will see;
- you would not bet on which option the user picks.

**Make it a default** when you would mark one option as recommended and expect the user to take it: following an existing pattern, a conventional value, a detail the source document already chose. Write the default as one sentence that states the decision in full, with its reason in a few words.

**Put defaults to the user as a block**, so that one answer settles many. Use one AskUserQuestion whose question text lists the defaults, numbered, one sentence each, at most 8 to a block, with the options `Accept all` and `Change some` (the user names the numbers; you then ask about those individually). Present a block when a topic's individual questions are done, and one last block before finalizing. Put a default to the user however confident you are of it: an accepted default is what gives its requirement a transcript answer to cite.

A decision the code settles completely is in neither pile: it is a fact, it goes in Technical Design with a survey citation, and there is nothing to ask.

**A default never changes an earlier answer.** Neither does the small print of an option. In recorded runs the user's own picks almost never collided; what collided was text forge wrote: one default against another, a default against a clause inside an option picked earlier, and a repair question's option against a default. The user accepts a block on trust and reads an option for the one decision it is about, so every other word you put in front of them is yours to get right. Three things, done as each question is written, keep the answers consistent as they come.

**(a) Code keeps a ledger of what is settled.** `decisions.md`, beside `transcript.md`, has one line per settled point. `forge answer` (rule 8) is its only writer, so that each line stays tied to the answer it came from: it takes the lines from the `"settles"` list you give with each answer, and refuses an answer that settles nothing without saying why. Give one entry for each accepted default (with its number as `"n"`) and one for each clause of a picked option:

```
"settles": [{"n": 11, "thing": "image builder", "aspect": "tier", "holds": "always the shared tier, whatever the pool's `tier`"}]
```

which becomes the line `- image builder: tier — always the shared tier, whatever the pool's `tier` — A-016.11`. Name the thing as narrowly as the answer does, and use the same name for the same thing every time: the lookup in (c) matches on it. When an answer replaces an earlier one, its `"replaces"` entry names the ledger line it retires and the command removes it, so the ledger holds only what holds now. The context file's rules and the A-AUTO facts go in the same way, as they are recorded.

**(b) Write every sentence the user can accept so that it cannot collide.** This covers a default, an option's description, and the options of a cold-read or reviewer question.
- **One decision per sentence.** A default settles one point. An option's description states the choice the question is about and nothing else, because a rider is accepted without being read: no second topic ("image builders are always shared" inside a question about spot handling), no promise about the rest of the system ("boat.dev behaviour otherwise unchanged").
- **What every option shares goes in the question.** Background and consequences that hold whichever option is picked are question text. Inside an option, they would enter the spec as words the user accepted.
- **Refer to what another answer settled.** Write "the runbook checks of A-017" and leave its number, list and names where they are: a restatement ("the five checks") is a second copy that goes stale when the first changes.
- **Name what the sentence covers.** Write "every pool node", not "every machine", when builders are also machines. Before you write `every`, `all`, `any`, `only`, `never`, `always`, `unchanged` or `not edited`, list the members of the class from the code and the ledger and check the sentence holds for each one; if it does not hold for one, name the ones it covers.

**(c) Look each sentence up in the ledger before you send it.** For every thing a new default or option touches, run `forge ledger --thing "<thing>"` (several `--thing` in one call) and read the lines it prints; add the block's own defaults to the comparison as you go, in order. `forge answer` also prints, as `same_thing`, the earlier lines about whatever an answer just settled: read them every time, because that is the last point a collision costs one question. Then:
- the ledger says nothing about it, or says the same: send it.
- the ledger says otherwise (the new sentence reverses, narrows, widens or adds an exception to a line): it is not a default. Take it out of the block and ask it by itself, quoting the earlier words, naming their A-NNN, and offering both ways: the earlier answer holds, or the new one replaces it. When it is one option of an individual question, say in the question which earlier words that option would replace.
- two defaults in the same block touch the same thing differently: settle it before the block goes out, by rewording both to name what each covers, or by asking.

A question you write to repair a conflict goes through (b) and (c) like any other: its options are new sentences and can collide with the ledger too.

**Record every replacement.** When any answer changes an earlier one, say so to the user in the question, and give one `"replaces"` entry per changed sentence with that answer (rule 8): the earlier answer's ID, the exact earlier words (a whole sentence or clause of at least four words), and the ledger line they retire. The command checks the words are in that answer or in what it accepted, refuses them otherwise, and writes under the new answer:

```
**Replaces:** A-009 — "the exact earlier words"
```

From then on those words are not a decision, and the validator fails a spec whose body still contains them.

**Follow up when an answer is vague**, because a builder cannot ask what it meant. Depth comes from the individual questions being the hard ones.

#### 5. Finish when the decisions are made; the user says when to finalize

Keep going while there are decisions in either pile. When both are empty, run `forge ledger` and read every line before you ask to finalize: two lines about the same thing that cannot both hold, or an answer a later one changed with no `**Replaces:**` line, is a conflict rule 4 let through. Ask the user about each one individually (which holds), record the replacement, and fix the ledger. This pass is what entitles you to tell the user you found no conflicts.

Then say so and ask once, with AskUserQuestion, whether to finalize, with options to finalize, to go deeper on a topic the user names, or to add something. Finalize on the user's word ("done", "finalize", "finished", or that option): they are the one who knows whether something is still missing. With both piles empty the interview is over, so a further question would only spend their attention.

**The question limit.** When the user passed `--max-questions`, `forge answer` prints `questions` and `max_questions` with each answer, and `limit_reached` when the limit is met. From then on ask no further interview question: tell the user the limit is reached and what is still open, and ask once whether to finalize with those points as stated defaults or to go on past the limit. Questions the cold read and the spec review raise after the spec is written are not counted: the spec cannot pass its gates without them.

#### 6. Use what research found

- **Ask what follows from a settled point.** If research verified that a library moved an API, the open question is the next one ("the SSE extension is now a separate package: stay on 1.9 for this feature, or migrate?"); the one research answered is closed.
- **Bring conflicts to the user.** When research contradicts what the user assumes, say so and ask, because the request may rest on the assumption: "You mentioned X; the current docs show Y. Which way?"
- **Ask about a LOW-confidence finding.** It is a question, not an assumption: nothing has confirmed it yet.

There is no running draft to keep. `transcript.md` and `decisions.md` are the record of the interview, both written by `forge answer` as each answer arrives, so an interrupted session loses nothing; the spec is written once, in the spec phase.

#### 7. Be adaptive

Base your next question on the previous answers. If the user mentions something unexpected, probe deeper: it is often the part of the request the survey could not show you, and a fixed script would pass over it.

#### 8. Verbatim transcript

Every question you ask and every answer the user gives goes into `transcript.md` verbatim, with a stable ID. The transcript is the source of truth; the structured `spec.md` is an index over it, and every citation in the spec resolves to an entry here.

`forge answer` is the only way an exchange reaches `transcript.md`, because it numbers the entry and updates the ledger in the same step. `forge <command>` here and everywhere below means the Forge command line in "Session information".

1. Call AskUserQuestion.
2. When the user answers, Write `answer.json` in the session directory:
   ```json
   {
     "question": "the exact text of the question, verbatim; for a block of defaults, the numbered defaults in full",
     "options": [{"label": "...", "description": "exactly as passed to AskUserQuestion"}],
     "answer": "the user's answer verbatim: the label AskUserQuestion returned plus any note they added, or their exact freeform words",
     "tags": ["ARCH_INVARIANT"],
     "label": "optional short descriptor",
     "replaces": [{"id": "A-009", "words": "the exact earlier words", "line": "A-009.2"}],
     "settles": [{"n": 3, "thing": "...", "aspect": "...", "holds": "..."}]
   }
   ```
   - `tags` is optional and is how a tag reaches the entry's heading: the command writes each one there, in square brackets after the ID. Rules 9 and 10 say which answers take which tag. Give the tag alone, without brackets or spaces, and several as separate items: `["ARCH_INVARIANT", "IMPLICIT_FACT:SECURITY"]`.
   - `label` is optional: a few words on what the answer is about ("readiness path"), which the command puts after the ID to help a reader find their way in a long interview.
   - `replaces` is optional, and rule 4 says when to give it. In it, `line` is the ledger line the words retire, or `"keep"` when none does.
   - `settles` is rule 4 (a). When the answer settled nothing (the user asked a question back, or chose `Change some`), give `"nothing_settled": "<why>"` in its place.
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
4. Only then ask the next question, so that a session that dies mid-interview has every answer up to the last one.

**One answer per run.** When the user settles several questions in one turn, write `answer.json` and run `forge answer` once for each, repeating their words where the answers are identical. A citation has to lead to one answer, and a spec that cites an ID the transcript does not have fails the gate as `DANGLING_CITATION`.

**The user's own words.** Copy them: if they said "operator stays generic, agent handles per-node stuff like IDM does", the entry holds that sentence, and neither "user wants operator to remain generic" nor "user confirmed X". A freeform answer that seems obvious or redundant goes in as well. A builder implements from the spec, so a paraphrase has it working from your reading of what the user said, one step away from what they meant before any code exists. Code placed in the wrong layer has been traced to exactly this: an entry that lost the user's own constraint.

AskUserQuestion returns only the label the user picked, so the option's description, or the question's own text for a block of defaults, is where the decision is written down. That is why both are recorded in full, and why a requirement may quote them.

#### 9. Architectural placement detection

As the user answers, watch for architectural placement language: statements about where code should live, which layer owns what, or what some component should know nothing about:

- "The operator stays generic — per-node logic happens in the agent"
- "X should never know about Y"
- "This has to go through {module}, not {other module}"
- "Reuse the existing {seam/RPC/interface} — don't add a parallel one"
- "{Component A} owns {concern}; {Component B} just calls it"
- "Treat X as a library — it can't depend on Y"

When an answer contains any of these, give `"tags": ["ARCH_INVARIANT"]` in its `answer.json` (rule 8). The tagged answers become the `## Global Invariants` section of the spec. They are the highest-priority constraints, since they decide where code lives as well as what it does: one missed here means a builder puts code in the wrong layer, and the work is reverted to fix it.

If the user's initial prompt already contains placement language, do one of two things, so that it has an entry to cite: confirm it with an explicit question (AskUserQuestion: "You said '{quote}' — is this a hard architectural constraint, or are you open to alternatives?"), or record the prompt's words verbatim as the Q-000/A-000 entry, with `"bootstrap": true` in `answer.json`.

#### 10. Implicit-fact tagging

The implicit facts phase, before this one, records the environmental facts that bear on this request. The user may still mention one during the interview that is not recorded yet ("we run this on edge POPs in 14 regions"). Put its tag in `tags` when you record that answer, so that it reaches the builder as the others do: here `"tags": ["IMPLICIT_FACT:NETWORK"]`. Take the category from "The categories" in the implicit facts phase (`research.md`, beside this file).

### Domain detection

Analyze the feature request and classify which domains apply. This sets where your questions go:

| Domain | Signals | Question focus |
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

Apply 1-3 primary domains, and cover the focus topics of each.

### Red flag detection

These words in the user's description usually hide an open decision. Each is a prompt to look for one, in the code first; what you find is then sorted by the rule "Ask only what only the user can answer" like any other decision (a question, a default, or a fact). None of them obliges a question.

| Red flag | Risk | What to find out |
|----------|------|---------------------|
| "simple" or "just" | Scope underestimation | "What makes this simpler than [similar feature in codebase]?" |
| No error handling mentioned | Incomplete thinking | "What happens when [operation] fails?" |
| "like X but for Y" | Hidden complexity in delta | "What specifically differs from X?" |
| "secure" without specifics | Security theater | "What threat model? What data classification?" |
| "ASAP" or "quick" | Shortcut pressure | "What can we defer to a later phase vs. must-have in the first?" |
| Vague acceptance criteria | Unverifiable requirements | "How would you test that this works?" |
| No mention of existing code | Greenfield assumption on brownfield | "How does this interact with [existing feature I found]?" |

### Question progression

The rounds below are topics to cover, not questions to ask. Cover each one by an individual question, by a default in a block, or from the code, as the rule "Ask only what only the user can answer" sorts it.

**Round 1: universal.** Grounded versions of these core topics:
- What does "done" look like? (verifiable acceptance criteria)
- What is explicitly out of scope?
- What related code already exists? (Reference what you found in survey)
- What happens when things go wrong?
- Who/what depends on this?

**Round 2 and on: domain-specific.** For each domain detected above, cover its "Question focus" topics. Where the survey shows how the codebase already does it (the auth pattern, the pagination style, the state-management library, the cache), following that is a default, not a question; ask only where this feature has a reason to diverge or the codebase has two ways.

**Round 3 and on: cross-cutting concerns.** Cover the ones that apply to this feature, sorted by that same rule:
- Blast radius: "What could break if this feature fails?"
- Rollback: "How do we undo this if it goes wrong?"
- Monitoring: "What metrics/alerts should we add?"
- Performance: "Latency/throughput budgets?"
- Documentation: "API docs, user docs, or internal docs needed?"

### Interview workflow

1. Read the reality document (if a survey ran)
2. Read any provided context, and the research findings in `reality.md`, as the rule "Use what research found" says
3. Detect domains and red flags from the feature name and the context
4. Sort the open decisions into the two piles of the rule "Ask only what only the user can answer"
5. Ask the first individual question using AskUserQuestion, written and looked up in the ledger as that same rule says
6. After the user responds, record the exchange with `forge answer`, as the rule "Verbatim transcript" says, and read what it prints
7. Ask the next individual question, or present a block of defaults when a topic's questions are done
8. When both piles are empty, ask whether to finalize, as the rule "Finish when the decisions are made" says; repeat from 4 if the user adds something
9. When the user says to finalize, go on to the spec phase
