
## Phase: synthesis

This phase runs when a survey ran. Read every survey file that exists in the survey directory (the run plan decides how many there are: up to four of architecture.md, data.md, surface.md, infra.md) and synthesize them into a single **reality document**. Write it to the reality path under "Session information" below. It holds what this codebase is; the research phase adds what is current outside it, when the run plan switches research on.

{{SYNTH_CONTEXT}}

Cross-reference the survey files' findings, resolve their contradictions, and put first what is relevant to the feature being built ("{{FEATURE_NAME}}"). The files pasted one after another would leave that work to the interview, which is grounded in this document.

For each foundation issue, write what it is, where it is (file:line), and whether the new feature depends on it, because the ones it depends on are put to the user.

Under "Request vs code", list every finding from the survey files' sections of that name, duplicates merged, each with file:line. Write "None found" when the request trace ran and found nothing, and "Not traced" when the run plan switched the trace off, so that the two cases can be told apart.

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
- Code the new feature will build on that needs fixing first

## Risks & Constraints
- Tight coupling areas
- Missing test coverage
- Tech debt that affects this feature area
- Performance considerations

## Request vs code
- [finding, with file:line]
```

### What the document does in the interview

The interview rule "Ask only what only the user can answer" says what happens to each "Request vs code" mismatch. Each foundation issue the new work depends on is treated the same way: it becomes a question to the user (fix it here, or treat it as separate work), because settling it silently in the spec would either add work the user did not ask for or build on code that does not work. An issue the user chooses to fix here becomes a requirement in the spec, to be met before the work that builds on it.

After writing the reality document, read the research phase file named below and go on to the research phase, or to the implicit facts phase when the run plan switched research off.
