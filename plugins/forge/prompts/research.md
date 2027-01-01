
## Phase: research

**Whether this runs.** The run plan decides, by the table in the command's "Run plan" section, because its first look is what shows whether the request leans on a dependency or an external API. `run-plan.md` in the survey directory records the decision. When research is off, spawn no researcher: write one line under `## Research Findings` in reality.md (when there is one) saying that research was skipped and why, so that a reader can tell a skipped step from one that found nothing. Then go on to the implicit facts phase.

What you know about a library may be out of date: versions, API surfaces and deprecated patterns move. Research checks the specific claims this spec will rest on, so the interview asks about the world as it is.

### What to research

- **The claims the run plan named**, one domain each: a library version reality.md reports, an API surface the request relies on, a dependency the request adds. Example: reality.md says "codebase uses htmx 1.9" → is 1.9 current, and did anything this feature touches change in 2.x?
- **Ecosystem orientation**, only when the feature category is new to this codebase (nothing of its kind exists in the survey): one domain for the common shape of such a feature, its usual decision points and its known failure modes. A feature that follows a pattern the codebase already has does not need it, because the pattern already answers those questions.

Research at most 4 domains, because each one is a researcher of its own to run and to read. If there are more candidates, keep the ones the spec depends on most.

### Procedure

1. Read reality.md in full, because the claims to check are in it.
2. List the domains, as above. Make each one a specific claim to verify or one feature category to orient on. A general topic ("what is htmx?") gives the researcher nothing to confirm or refute.
3. For each domain, spawn a researcher via the Agent tool: `subagent_type: "forge:researcher"`, or `subagent_type: "general-purpose"` with the full content of `{{PLUGIN_ROOT}}/agents/researcher.md` as the prompt, because the general type does not carry the researcher's instructions. Give it:
   - the specific claim to verify, or "ecosystem orientation for <feature category>";
   - the output path: `{{SURVEY_DIR}}/research-{domain-slug}.md`;
   - any decision the user's context already locked, so that it is not researched as an open choice.
4. Spawn all researchers in a single message so they run in parallel, and wait for all of them, because the next step collects what each one found.
5. Append a `## Research Findings` section to reality.md, where the interview and the spec's citations look for it:
   ```markdown
   ## Research Findings

   ### {domain-slug-1}
   **Confidence:** HIGH / MEDIUM / LOW
   **Verdict:** [one-line summary of what the researcher found]
   **Actionable:** [what to ask in the interview or state in the spec]

   ### {domain-slug-2}
   ...
   ```
   Write it from the summary each researcher returns. The researcher's whole file stays in the survey directory for the spec to cite.

### What the findings do in the interview

The interview rule "Use what research found" says how each finding, its confidence level and any conflict with what the user said turn into questions. Keep the confidence level with every finding you record, because that rule depends on it.

After writing the research findings, go on to the implicit facts phase.
