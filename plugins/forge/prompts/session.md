
## SESSION INFORMATION

- **Feature:** {{FEATURE_NAME}}
- **Feature Slug:** {{FEATURE_SLUG}}
- **Forge command:** `{{FORGE_CMD}} --dir {{OUTPUT_DIR}}/{{FEATURE_SLUG}} <command>` — where a phase says `forge <command>`, run this. Every command prints one JSON line; read `ok` in it.
- **Transcript File:** {{TRANSCRIPT_PATH}} (written only by `forge answer`, immediately after each answer — see R2 rule #8)
- **Decision Ledger:** {{OUTPUT_DIR}}/{{FEATURE_SLUG}}/decisions.md (written by `forge answer`; read with `forge ledger`)
- **Final Spec:** {{SPEC_PATH}} (write here when user says done)
- **JSON Spec:** {{JSON_PATH}} (write here when user says done)
- **Progress:** {{PROGRESS_PATH}} (write here when user says done)
- **Survey Directory:** {{SURVEY_DIR}} (agents write here)
- **Reality Document:** {{REALITY_PATH}} (synthesized survey)
- **State File:** {{STATE_PATH}} (delete when done; `forge` keeps its `phase:` line current)
- **Phase Files:** {{PHASE_DIR}} (research.md, interview.md, spec.md; keep them)
- **Started:** {{TIMESTAMP}}
- **Project Language:** {{PROJECT_LANG_SHOWN}}
- **Survey:** {{SURVEY_MODE}}
- **Focus Directories:** {{FOCUS_SHOWN}}
- **Question limit:** {{MAX_QUESTIONS_SHOWN}} (`--max-questions`; `forge answer` says when it is reached — see R2 rule #5)
{{USER_INTENT_LINE}}

---

{{USER_INTENT_BLOCK}}

## BEGIN NOW

{{BEGIN_NOW}}
