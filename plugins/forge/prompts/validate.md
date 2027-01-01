
## Phase: validation

### What you check yourself

These are judgement calls the validator does not make. Fix what you find in the spec.

- **File references.** Every file path in the spec exists (Glob or Read), or is marked "[NEW]" as a proposed file. Fix a wrong path, because a builder opens the files the spec names.
- **Symbol references.** Key functions and types the spec names exist (Grep). Fix a wrong name for the same reason.
- **Coverage.** Every user story has acceptance criteria; everything the answers say a user or test must be able to observe has an Observable Truth; every happy path has its error case; nothing the user asked for is missing (auth mentioned but no logout story). A builder builds what the spec says, so what is missing here is missing from the result.

### The verbatim-fidelity gate

`forge validate` is the gate, and the line it prints is the result. Run it in place of checking or predicting its findings yourself: it blocks in code so that Claude's wording is not passed downstream as the user's.

```bash
forge validate --seal
```

It first puts the transcript as it stands now under the spec as its appendix (so answers given after the body was written are in it), then checks the session's spec against its transcript and prints one JSON line.

- **`ok` true**: the gate passed and the spec is sealed. Go on with the finalization sequence.
- **`ok` false with `failures`**: each entry names the item, the reason and the fix. Fix every one, run it again, and repeat until `ok` is true.
- **`ok` false with an `error` that names a file**: the file could not be written. Clear what is in its way and run it again.

It checks, in code: the transcript's depth; the required sections and typed tables; that every Locked item carries a quote of what the cited answer said or accepted, and that the quote states the decision; that every bullet and row in the cited sections has a citation; that every citation resolves to a real answer and none points at a question; that no requirement rests on a survey file alone; that every answer is cited somewhere; and that the appendix holds the whole transcript.

How to fix a failure, by kind:

- **The quote is wrong** (`NOT_VERBATIM`, `LOCKED_QUOTE_IS_LABEL`): copy the right words from the transcript, or re-classify the item as Flexible when the user gave the what and not the how.
- **The source does not exist** (`DANGLING_CITATION`, `SURVEY_ONLY_REQUIREMENT`, an uncited bullet): the spec says something nobody said. Find the answer that backs it, or delete it. If it needs a decision the user never made, return to the interview phase and ask.
- **An answer is unused** (`UNCITED_ANSWERS`): cite it where it applies, since it may have been dropped by mistake. Informational is a fine home for context.
- **A typed table is missing or malformed**: follow the message. The rules of the spec phase say what an empty table holds.

