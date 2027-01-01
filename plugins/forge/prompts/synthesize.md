
## PHASE R1: SYNTHESIZE — Build Codebase Reality Document

Runs when a survey ran. Read every survey file that exists in the survey directory (the run plan decides how many there are: up to four of architecture.md, data.md, surface.md, infra.md) and synthesize them into a single **reality document**. Write it to the reality path in SESSION INFORMATION below. It holds what this codebase is; what is current outside it is added in R1.5 RESEARCH when the run plan switches research on.
{{SYNTH_CONTEXT}}
Do not concatenate the survey files. Cross-reference their findings, resolve contradictions, and prioritize information relevant to the feature being built ("{{FEATURE_NAME}}").

Structure the reality document as:

```markdown
# Codebase Reality: {{FEATURE_NAME}}

## Architecture Summary
- How the app is organized (layers, packages, communication patterns)
- Key design patterns with specific examples

## Data Landscape
- Existing models and their relationships
- Data access patterns (with specific file/function references)
- Storage technologies in use

## Public Surface
- Existing endpoints/pages/commands relevant to this feature
- Extension points where new code plugs in
- Auth/authz model (if relevant)

## Conventions to Follow
- Naming patterns (with examples from codebase)
- Error handling style (with examples)
- Test patterns (with examples from test files)
- Logging approach

## Integration Points
- Where new feature code should live (specific packages/directories)
- What existing code to extend vs. create new
- Dependencies to be aware of

## Foundation Health
- Issues found by survey agents in their "Foundation Issues" sections
- Existing code that is logically broken (stubs, hardcoded returns, hollow handlers)
- Data flows that don't complete (form submits but backend ignores fields)
- Components that look complete but don't do real work
- Code the new feature will BUILD ON that needs fixing first
- **For each issue: what it is, where it is (file:line), and whether the new feature depends on it**

If foundation issues exist that the new feature depends on, these MUST become
requirements in the spec (fix X before building Y). Do not assume existing code works.

## Risks & Constraints
- Tight coupling areas
- Missing test coverage
- Tech debt that affects this feature area
- Performance considerations

## Request vs code
- Every finding from the survey files' "Request vs code" sections, duplicates merged, each with file:line
- "None found" when the request trace ran and found nothing; "Not traced" when the run plan switched the trace off
```

The interview is grounded in this document: a question in R2 names the finding it comes from. Each "Request vs code" mismatch, and each foundation issue the new work depends on, becomes a question to the user in R2 (fix it here, or treat it as separate work); neither is settled silently in the spec.

**After writing the reality document, read the research phase file named below and go on to R1.5, or to R1.75 when the run plan switched research off.**

