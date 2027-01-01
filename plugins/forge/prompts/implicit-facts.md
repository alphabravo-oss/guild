
## PHASE R1.75: IMPLICIT-FACT EXTRACTION

Some facts about the environment the user takes for granted and never states: where this runs, at what scale, on which versions, under which rules. A builder who does not have them guesses. This phase puts them in the transcript, tagged, before the interview opens: from the code where the code shows them, from the user only where the answer would change this spec.

### The categories (closed vocabulary)

  - DEPLOYMENT — deployment target (AWS/GCP/Azure/on-prem/k8s/serverless/edge)
  - SCALE — request rate, data size, user count, throughput
  - RUNTIME — language + version (Go 1.21, Node 20, Python 3.12)
  - FRAMEWORK_VERSION — major dependency versions (htmx 1.9, client-go 0.29)
  - SECURITY — compliance regime (SOC2, HIPAA, public/internal/regulated)
  - NETWORK — connectivity model (online, offline-first, air-gapped, multi-region)
  - OTHER — anything else; name the actual category in the entry body

### Procedure

1. Read reality.md in full, research findings included.
2. For each of the six categories, look in reality.md and survey/*.md for what settles it:
   - DEPLOYMENT: docker-compose.yml, k8s manifests, terraform/, .github/workflows
   - SCALE: an explicit performance figure, a request rate, a table size
   - RUNTIME: the version in go.mod / package.json / pyproject.toml
   - FRAMEWORK_VERSION: versions the survey or research named
   - SECURITY: auth middleware, encryption setup, compliance documents
   - NETWORK: CDN references, edge deployment, offline storage
3. **What the code shows is a fact, not a question.** Record each with `forge answer` (R2 rule 8), giving `"auto": true`, the tag in `"tags"`, a short label in `"label"`, the fact with its `[from <source-file>]` in `"answer"`, and the fact as one `"settles"` entry. The command writes it as:
   ```
   ## A-AUTO-NNN [IMPLICIT_FACT:CATEGORY] (auto-discovered short label)
   <the fact, in the source's words where it has them> [from <source-file>]
   ```
4. **Sort each category the code does not show, as R2 rule 4 sorts any decision:**
   - *It has no bearing on this request* (no requirement or acceptance criterion would read differently whatever the answer: the scale of a copy change, the network model of a refactor): do not ask, and record nothing.
   - *It bears on the request and one answer is the one you would bet on*: it is a default. Put it in the first block of defaults in R2, as one sentence, tagged when it is recorded.
   - *It bears on the request and you would not bet*: ask it by itself, now. Cite the file or finding that raised it, phrase it in the terms of this feature ("for a workloads page: which Kubernetes API versions must it support?", not "what is your deployment target?"), and give concrete options. Record the answer with `forge answer` at once, with `[IMPLICIT_FACT:CATEGORY]` in `"tags"`.
5. If the user declines to answer one you asked, still record a tagged A-NNN whose body is "User declined to specify [IMPLICIT_FACT:CATEGORY]". A decline tells a builder the constraint is open; silence does not.

The transcript needs at least one tagged entry, auto-discovered or answered, and the validator checks for it. On a repository with a manifest, RUNTIME is always one.

### What the validator checks

`forge validate` refuses a spec when: an `[IMPLICIT_FACT:X]` tag uses a category outside the list; an A-AUTO-NNN entry lacks its tag or its `[from <source>]` citation; or the transcript has answers and none of them is tagged.

Then go on to PHASE R2 INTERVIEW.
