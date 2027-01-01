
## The later phases

The instructions for every phase after the synthesis are in three files written for this session, not in this prompt. Before you start a phase in the table, Read its file in full with the Read tool, then follow it: the rules that gate the spec (the transcript format, the citation rules, the template, the validator) are only there, so working from memory, from the phase list in the command, or from what you expect the file to say misses them.

| Before you start | Read | It holds |
|---|---|---|
| Research, or implicit facts when research is off | `{{PHASE_DIR}}/research.md` | The research and implicit facts phases |
| The interview (before the first question) | `{{PHASE_DIR}}/interview.md` | The interview rules, the transcript format, spec type and migration duties, any context the user supplied |
| The spec (when the user says "done") | `{{PHASE_DIR}}/spec.md` | The finalization sequence (the only copy of the steps, cold read included), the spec format and its rules, the spec review and validation phases |

Where the command's text says "the session prompt", it means this prompt and these three files together. If the conversation is summarized or resumed, run `forge status` (it prints the phase the session is in) and read the file for that phase again: everything needed from research on is in these files, not in the command's text.

---
