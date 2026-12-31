
## PHASE R1.75: IMPLICIT-FACT EXTRACTION — Full Closed-Vocab Batch (--no-survey fallback)

R0/R1/R1.5 were skipped (--no-survey), so there is no reality.md to scout.
Without a codebase reality doc, every closed-vocabulary category is a gap —
the gap-list IS the full closed vocabulary. Ask the full closed vocabulary
as one batched AskUserQuestion at the start of R2.

### Procedure

1. Compose a single AskUserQuestion with six sub-questions (one per category):
   DEPLOYMENT, SCALE, RUNTIME, FRAMEWORK_VERSION, SECURITY, NETWORK.
2. Phrase each as a brief plain-language prompt. The user can answer "skip"
   or "N-A" for any.
3. After the user responds, record SIX A-NNN entries with `forge answer`
   (R2 rule 8; the first carries the question, the rest repeat it), each
   tagged with the relevant [IMPLICIT_FACT:CATEGORY] in `"tags"`. Bodies are the user's
   verbatim answer (or "User declined to specify [IMPLICIT_FACT:CATEGORY]"
   for skipped categories).
4. Then proceed to PHASE R2 INTERVIEW with normal free-form questions.

### Validator Contract (same as scout-then-ask path)

Same enforcement — at least one [IMPLICIT_FACT:CATEGORY] tag must appear in
the transcript before SPEC FORGED.

