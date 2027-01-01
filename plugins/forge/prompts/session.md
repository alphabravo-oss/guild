
## Session information

- **Feature:** {{FEATURE_NAME}}
- **Feature slug:** {{FEATURE_SLUG}}
- **Session directory:** `{{SESSION_DIR}}`. This is what "the session directory" means in every phase. It and the paths below are relative to the project root.
- **Forge command line:** `{{FORGE_LINE}}`. Where a phase says `forge <command>`, run this line with that command in it. Every command prints one JSON line; read `ok` in it, because it says whether the command did its work.
- **Transcript file:** {{TRANSCRIPT_PATH}} (the interview rule "Verbatim transcript" says how it is written)
- **Decision ledger:** {{OUTPUT_DIR}}/{{FEATURE_SLUG}}/decisions.md (written by `forge answer`; read with `forge ledger`)
- **Spec path:** {{SPEC_PATH}} (written in the spec phase)
- **JSON spec:** {{JSON_PATH}} (written by `forge validate --seal` when the spec passes)
- **Survey directory:** {{SURVEY_DIR}} (the survey agents write here)
- **Reality path:** {{REALITY_PATH}} (the reality document, written in the synthesis phase)
- **State file:** {{STATE_PATH}} (`forge` keeps its `phase:` line current; the finalization sequence says when to delete it)
- **Phase files:** {{PHASE_DIR}} (research.md, interview.md, spec.md; keep them, because a resumed or amended session reads them again)
- **Started:** {{TIMESTAMP}}
- **Project language:** {{PROJECT_LANG_SHOWN}}
- **Survey:** {{SURVEY_MODE}}
- **Focus directories:** {{FOCUS_SHOWN}}
- **Question limit:** {{MAX_QUESTIONS_SHOWN}} (`--max-questions`; the interview phase says under "The question limit" what to do when it is reached)

---

{{USER_INTENT_BLOCK}}

## Begin now

{{BEGIN_NOW}}
