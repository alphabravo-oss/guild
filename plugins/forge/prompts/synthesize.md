
## PHASE R1: SYNTHESIZE — Build Codebase Reality Document

Read ALL 4 survey files (architecture.md, data.md, surface.md, infra.md) and synthesize them into a single **reality document**. Write this to the reality path specified in SESSION INFORMATION below. The reality document captures inside-in codebase knowledge. Ecosystem orientation is added later in R1.5 RESEARCH.
{{SYNTH_CONTEXT}}
**Key instruction:** Do NOT just concatenate the survey files. Synthesize them — cross-reference findings, resolve contradictions, and prioritize information relevant to the feature being built ("{{FEATURE_NAME}}").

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
```

This document is the foundation for every interview question. Every question you ask in R2 should reference specific findings from this document. If foundation health issues were found, ask the user whether to fix them as part of this feature or treat them as separate work.

**After writing the reality document, proceed to PHASE R1.5 (RESEARCH).**

