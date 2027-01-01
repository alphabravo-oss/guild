# Style of forge's prompt files

This note covers every file under `plugins/forge/commands`, `plugins/forge/prompts` and `plugins/forge/agents`. The two files under `plugins/forge/references` belong to the brownfield run, which is deprecated and no longer maintained, and are left as they are.

The reader of a prompt file is a model that follows it once, in a session, with no one to ask. One style across the files keeps a difference in wording from reading as a difference in meaning.

## What the test checks

`plugins/forge/tests/test_style.py` checks these in every file, and its comments say how each is judged. To check one file, run `cd plugins/forge && uv run --with pytest pytest -q tests/test_style.py -k <file name>`.

- **Headings are in sentence case.** Proper names, file names, flags and tokens such as `MIGRATION` keep their own capitals. A heading shown inside a code fence belongs to the document it shows and keeps its text, because code matches the headings of a spec.
- **A paragraph is one line.** So is a list item. A wrapped paragraph turns a one-word change into a diff of several lines, and a search for a phrase misses it where it breaks.
- **No capitals for emphasis.** The words MUST, NEVER, ALWAYS, CRITICAL, IMPORTANT, NOT, ONLY, STOP, FIRST, AND, OR are not written in capitals, inside backticks and code fences too. A reason persuades where capitals only raise the volume. Tokens that are capitals by design, such as `ARCH_INVARIANT` or `NOT_VERBATIM`, are on the test's list or are one word to it.
- **No line opens with "You are".** Say what the work is for, not who the reader is.
- **No internal codes in the body.** PROBE-01, INTENT-01, TEST-01 and Phase 7 mean nothing to the reader. An `id:` in an agent's frontmatter stays.
- **No R labels for phases outside backticks and code fences.** R3.5 and its like appear only inside backticks, where a session written by an older forge needs them explained.

`prompts/usage.txt` is a plain-text screen. It keeps its section labels in capitals and its indented, wrapped lines, and is checked for the capitalised words, the codes and the R labels.

## What a reviewer checks

The style test does not check these. They are for the person reviewing a change. Other tests catch part of the rules on pointers and on text that code matches, such as a numbered pointer in `commands/resume.md` or a changed spec heading in `prompts/spec.md`, so a green suite does not settle either.

- **A rule is stated in one file**, the one whose phase applies it. Another file that needs the rule points at it by name, because two copies drift apart.
- **A rule carries its reason**, in the same sentence or the next. A reader who knows why can handle the case the rule did not foresee. Where nobody can find the reason, leave the rule without one and say so in the change; do not invent one.
- **A rule says what to do.** A prohibition stays only where no positive form says the same thing.
- **Pointers use names, not numbers.** "The cold read" survives a new step being added above it; "step 5" does not.
- **Each phase has one name:** run plan, survey, synthesis, research, implicit facts, interview, spec, cold read, spec review, validation.
- **Bold marks a run-in label or a term being defined.** Inside a sentence it is not used for emphasis.
- **An agent file opens its body with one sentence** saying what the agent is there to do.
- **Text that code matches stays exactly as it is:** spec headings, citation forms, tags, failure names, command names and JSON keys.

Length is not a goal in either direction. Leave out what the reader does not need, and keep what a rule needs to be followed.
