
## PHASE R1.5: RESEARCH — Targeted Online Research

Before interviewing, verify your technical assumptions against the current ecosystem AND gather ecosystem orientation for the feature category. Your training data is 6-18 months stale — library versions, API surfaces, and deprecated patterns may have shifted. Ecosystem orientation (common shapes, known failure modes, gotchas) helps the R2 interviewer ask domain-aware questions instead of treating every feature as novel.

### Purpose

R1.5 covers two complementary jobs in one pass:
- **(a) Stale-knowledge invalidation** — verify specific technical claims in reality.md (library versions, API surfaces, deprecated patterns).
- **(b) Ecosystem orientation** — for the feature category, surface the common shape, 3-5 gotchas, and questions the user probably hasn't thought about.

Examples:
- Reality.md says "codebase uses htmx 1.9" → research: is 1.9 still current? Any breaking changes in 2.x relevant to this feature? What gotchas do people hit with htmx SSE?
- Reality.md says "uses client-go v0.29 for Kubernetes API" → research: current stable version? Deprecated APIs since 0.29? What shape does a listing page for Deployments typically take?
- Feature requires a library not yet in the codebase → research: what's the current recommended option, and what are the pitfalls?

**R1.5 runs when the run plan (the command's RUN PLAN section) switches research on.** With no run plan, it runs when survey ran (i.e., when --no-survey was NOT passed). Even if reality.md has no verifiable library claims, spawn at least 1 researcher covering ecosystem orientation for the feature category — the R2 interviewer needs outside-in context. The only skip path is the --no-survey branch below.

### Procedure

1. Read reality.md in full
2. Identify 1-4 research domains:
   - **At minimum**: 1 ecosystem-orientation domain for the feature category (e.g., "workloads-listing-page-patterns", "file-upload-ux-patterns")
   - **If claims exist**: up to 3 additional stale-knowledge domains (library versions, API surfaces, deprecated patterns) — total capped at 4
3. For each domain, spawn a `researcher` agent via the Agent tool. Use `subagent_type: "forge:researcher"`, or `subagent_type: "general-purpose"` with the full content of `${CLAUDE_PLUGIN_ROOT}/agents/researcher.md` as the prompt. Include in the prompt:
   - The specific claim to verify OR the "ecosystem orientation for <feature category>" framing
   - The output path: `{{SURVEY_DIR}}/research-{domain-slug}.md`
   - Any locked decisions from user context (if passed)
4. Spawn ALL researchers in a SINGLE message for parallelism
5. Wait for all researchers to return
6. Append a `## Research Findings` section to reality.md:
   ```markdown
   ## Research Findings

   ### {domain-slug-1}
   **Confidence:** HIGH / MEDIUM / LOW
   **Verdict:** [one-line summary of what the researcher found]
   **Actionable:** [what to tell the interviewer or flag in the spec]

   ### {domain-slug-2}
   ...
   ```

### Rules

- **Never** research generic topics ("what is htmx?"). Always verify a specific claim OR orient against a specific feature category.
- **Never** spawn more than 4 researchers per session. If there are more than 4 candidate domains, pick the highest-risk ones + keep the ecosystem-orientation slot.
- Skip R1.5 only when the run plan switched research off or --no-survey was passed. When it runs, research the claims the run plan named; add the ecosystem-orientation researcher when the feature category is new to this codebase.
- **Carry confidence forward.** If a researcher returns LOW confidence, the interviewer must ask the user to decide rather than assuming.
- **Conflicts go to the user.** If research contradicts something the user said in the initial prompt, surface it in R2 INTERVIEW as an explicit question: "You mentioned X but research shows Y — which way?"

**After writing research findings to reality.md, proceed to PHASE R2.**

