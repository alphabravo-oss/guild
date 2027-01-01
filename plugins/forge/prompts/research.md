
## PHASE R1.5: RESEARCH — Targeted Online Research

**Whether this runs is the run plan's decision** (the command's RUN PLAN section): it runs when the request adds or upgrades a dependency, or relies on an external API, a protocol, or library behaviour that differs between versions. When the run plan switched research off, or `--no-survey` was passed, do not spawn a researcher: write one line under `## Research Findings` in reality.md (when there is one) saying research was skipped and why, and go on to R1.75.

What you know about a library may be out of date: versions, API surfaces and deprecated patterns move. Research checks the specific claims this spec will rest on, so the interview asks about the world as it is.

### What to research

- **The claims the run plan named**, one domain each: a library version reality.md reports, an API surface the request relies on, a dependency the request adds. Example: reality.md says "codebase uses htmx 1.9" → is 1.9 current, and did anything this feature touches change in 2.x?
- **Ecosystem orientation, only when the feature category is new to this codebase** (nothing of its kind exists in the survey): one domain for the common shape of such a feature, its usual decision points and its known failure modes. A feature that follows a pattern the codebase already has does not need it.

At most 4 domains. If there are more candidates, keep the ones the spec depends on most.

### Procedure

1. Read reality.md in full.
2. List the domains, as above. Each is a specific claim to verify or one feature category to orient on, never a general topic ("what is htmx?").
3. For each domain, spawn a researcher via the Agent tool: `subagent_type: "forge:researcher"`, or `subagent_type: "general-purpose"` with the full content of `{{PLUGIN_ROOT}}/agents/researcher.md` as the prompt. Give it:
   - the specific claim to verify, or "ecosystem orientation for <feature category>";
   - the output path: `{{SURVEY_DIR}}/research-{domain-slug}.md`;
   - any decision the user's context already locked.
4. Spawn all researchers in a single message, and wait for all of them.
5. Append a `## Research Findings` section to reality.md:
   ```markdown
   ## Research Findings

   ### {domain-slug-1}
   **Confidence:** HIGH / MEDIUM / LOW
   **Verdict:** [one-line summary of what the researcher found]
   **Actionable:** [what to ask in the interview or state in the spec]

   ### {domain-slug-2}
   ...
   ```
   You read each researcher's summary, not its whole file; the file stays in the survey directory for the spec to cite.

### What the findings do in the interview

- **Carry confidence forward.** A LOW-confidence finding is a question for the user, not an assumption.
- **Conflicts go to the user.** If research contradicts something the user said, ask it in R2: "You mentioned X; the current docs show Y. Which way?"
- **Do not ask what research settled.** Ask the question that follows from a finding, not the one it answered.

**After writing the research findings, go on to PHASE R1.75.**
