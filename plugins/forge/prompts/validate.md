
## PHASE R4: VALIDATE — Check Before Declaring Done

### What you check yourself

These are judgement calls the validator does not make. Fix what you find in the spec.

- **File references.** Every file path in the spec exists (Glob or Read), or is marked "[NEW]" as a proposed file. Fix a wrong path.
- **Symbol references.** Key functions and types the spec names exist (Grep). Fix a wrong name.
- **Coverage.** Every user story has acceptance criteria; everything the answers say a user or test must be able to observe has an Observable Truth; every happy path has its error case; nothing the user asked for is missing (auth mentioned but no logout story).

### The Verbatim-Fidelity Gate (hard stop, in code)

`forge validate` is the gate and the line it prints is the result. Do not self-check in its place, and do not predict its findings: run it.

```bash
forge validate --seal
```

It first puts the transcript as it stands now under the spec as its appendix (so answers given after the body was written are in it), then runs `validate-spec.py` on the session's spec and transcript and prints one JSON line.

- **`ok` true**: the gate passed and the spec is sealed. Go on to step 8 of the FINALIZATION SEQUENCE.
- **`ok` false**: `failures` lists each one with the item, the reason and the fix. Fix every one, run it again, and repeat until `ok` is true.

It checks, in code: the transcript's depth; the required sections and typed tables; that every Locked item carries a quote of what the cited answer said or accepted, and that the quote states the decision; that every bullet and row in the cited sections has a citation; that every citation resolves to a real answer and none points at a question; that no requirement rests on a survey file alone; that every answer is cited somewhere; and that the appendix holds the whole transcript.

How to fix a failure, by kind:

- **The quote is wrong** (`NOT_VERBATIM`, `LOCKED_QUOTE_IS_LABEL`): copy the right words from the transcript, or re-classify the item as Flexible when the user gave the what and not the how.
- **The source does not exist** (`DANGLING_CITATION`, `SURVEY_ONLY_REQUIREMENT`, an uncited bullet): you wrote something nobody said. Find the answer that backs it, or delete it. If it needs a decision the user never made, return to R2 and ask.
- **An answer is unused** (`UNCITED_ANSWERS`): cite it where it applies (Informational is a fine home for context), or it was dropped by mistake.
- **A typed table is missing or malformed**: follow the message; an empty table uses the sentinel row.

Never finalize with a failure outstanding, and never output `<promise>SPEC FORGED</promise>` before it prints `ok` true. Making this blocking is what keeps Claude's wording from being passed downstream as the user's.

