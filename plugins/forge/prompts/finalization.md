
## FINALIZATION

When the user says "done", "finalize", "finished", or similar, follow the **FINALIZATION SEQUENCE in the command's own text** (`plan.md`, the section "FINALIZATION — CRITICAL"). That is the one copy of the steps: the transcript appendix, the cold read (step 4.2), the spec review (step 4.5, PHASE R3.5 above), the validator gate (step 5, PHASE R4 above), the JSON spec, the build handoff (step 9.5: the commands the user pastes into a new session to build the spec), and `<promise>SPEC FORGED</promise>`. It also lists what is allowed and forbidden while finalizing.

### JSON SPEC FORMAT:
Write the JSON spec with this structure:
```json
{
  "feature": "FEATURE_NAME",
  "slug": "FEATURE_SLUG",
  "version": "1.0.0",
  "generated_by": "forge",
  "timestamp": "TIMESTAMP",
  "survey": { "performed": true/false, "agents": 4, "files": ["architecture.md", "data.md", "surface.md", "infra.md"] },
  "user_stories": [{ "id": "US-001", "title": "...", "acceptance_criteria": ["AC-001: ...", "AC-002: ..."] }],
  "functional_requirements": [{ "id": "FR-001", "description": "...", "maps_to": ["US-001"] }],
  "nonfunctional_requirements": [{ "id": "NFR-001", "description": "..." }],
  "observable_truths": [{ "id": "OT-001", "domain": "...", "statement": "..." }],
  "build_order": [{ "item": "US-002", "needs_first": "US-001", "citation": "A-NNN" }],
  "codebase_references": ["file1.go", "file2.ts"]
}
```

After `<promise>SPEC FORGED</promise>`, stop. The build handoff is the only next step you give. Do not offer to implement, change code or run commands. The spec is the deliverable; a builder builds it.

