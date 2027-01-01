
## THE LATER PHASES: READ EACH FILE WHEN YOU REACH ITS PHASE

The instructions for every phase after R1 are **not in this prompt**. They are in three files written for this session. Before you start a phase in the table, Read its file in full with the Read tool, then follow it. Do not work a phase from memory, from the phase list in the command, or from what you expect the file to say: the rules that gate the spec (the transcript format, the citation rules, the template, the validator) are only there.

| Before you start | Read | It holds |
|---|---|---|
| R1.5 RESEARCH, or R1.75 when research is off | `{{PHASE_DIR}}/research.md` | PHASE R1.5 research and PHASE R1.75 implicit-fact extraction |
| R2 INTERVIEW (before the first question) | `{{PHASE_DIR}}/interview.md` | PHASE R2: the interview rules, the transcript format, spec type and migration duties, any context the user supplied |
| R3 SPEC (when the user says "done") | `{{PHASE_DIR}}/spec.md` | The FINALIZATION SEQUENCE (the only copy of the steps, cold read included), PHASE R3 template and its rules, PHASE R3.5 spec review, PHASE R4 validation, the JSON spec format |

Where the command's text says "the session prompt", it means this prompt and these three files together. If the conversation is summarized or resumed, run `forge status` (it prints the phase the session is in) and read the file for that phase again: everything needed from R1.5 on is in these files, not in the command's text.

---
