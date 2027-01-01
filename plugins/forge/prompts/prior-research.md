
## Prior research in the context

The provided context already contains research output (from GSD or another planning tool), and your survey agents may find overlapping information. Adapt the interview to it, so the user is not asked again what that research answered.

### Leave out what it covers

- Generic tech stack questions
- Generic architecture questions
- Generic feature discovery

### Probe where it is thin

Prior research is usually broad but shallow, so spend the questions on:

- **Acceptance criteria**: "research identified [feature] — what proves it works?"
- **Edge cases**: "what happens when [feature] hits [failure mode]?"
- **Constraints**: "research recommends [tech] — version/deployment constraints?"
- **Pitfall handling**: "research flagged [pitfall] — user-facing behavior?"
- **Verification**: "what command proves [requirement] works?"

### Merge it with the survey

Cross-reference the prior research with what your survey agents found, because it may have been written without reading this code. Where the two agree, there is nothing to ask. Where they conflict, ask the user. Where the prior research has gaps, the survey fills them.

