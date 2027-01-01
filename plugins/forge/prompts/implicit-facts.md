
## Phase: implicit facts

Some facts about the environment the user takes for granted and never states: where this runs, at what scale, on which versions, under which rules. A builder who does not have them guesses. This phase puts them in the transcript, tagged, before the interview opens: from the code where the code shows them, from the user only where the answer would change this spec.

### The categories (closed vocabulary)

- DEPLOYMENT: deployment target (AWS/GCP/Azure/on-prem/k8s/serverless/edge)
- SCALE: request rate, data size, user count, throughput
- RUNTIME: language and version (Go 1.21, Node 20, Python 3.12)
- FRAMEWORK_VERSION: major dependency versions (htmx 1.9, client-go 0.29)
- SECURITY: compliance regime (SOC2, HIPAA, public/internal/regulated)
- NETWORK: connectivity model (online, offline-first, air-gapped, multi-region)
- OTHER: anything else; name the actual category in the entry body, because the tag says only OTHER

### Procedure

1. Read `reality.md` in full, research findings included, because it is where most of these facts are already written down.
2. For each of the six named categories, look in `reality.md` and `survey/*.md` for what settles it:
   - DEPLOYMENT: docker-compose.yml, k8s manifests, terraform/, .github/workflows
   - SCALE: an explicit performance figure, a request rate, a table size
   - RUNTIME: the version in go.mod, package.json or pyproject.toml
   - FRAMEWORK_VERSION: versions the survey or research named
   - SECURITY: auth middleware, encryption setup, compliance documents
   - NETWORK: CDN references, edge deployment, offline storage
3. **Record what the code shows.** It is a fact, so the user is not asked about it. Record each one with `forge answer` (the interview rule "Verbatim transcript" describes the command), giving `"auto": true`, the tag in `"tags"`, a short label in `"label"`, the fact with its `[from <source-file>]` in `"answer"`, and the fact as one `"settles"` entry. The command writes it as:
   ```
   ## A-AUTO-NNN [IMPLICIT_FACT:CATEGORY] (auto-discovered short label)
   <the fact, in the source's words where it has them> [from <source-file>]
   ```
4. **Sort each category the code does not show**, as the interview rule "Ask only what only the user can answer" sorts any decision, so that the user is asked only what would change this spec:
   - **No bearing on this request:** no requirement or acceptance criterion would read differently whatever the answer, such as the scale of a copy change or the network model of a refactor. Leave it out: ask nothing and record nothing.
   - **Bears on the request, and you would bet on one answer:** it is a default. Put it in the interview's first block of defaults as one sentence, and give the tag when the block is recorded.
   - **Bears on the request, and you would not bet:** ask it by itself, now. Cite the file or finding that raised it, phrase it in the terms of this feature ("for a workloads page: which Kubernetes API versions must it support?" rather than "what is your deployment target?"), and give concrete options, so the user can see what depends on the answer. Record the answer with `forge answer`, with `IMPLICIT_FACT:CATEGORY` in `"tags"`.
5. If the user declines to answer one you asked, still record a tagged A-NNN whose body is "User declined to specify [IMPLICIT_FACT:CATEGORY]". A decline tells a builder the constraint is open; silence does not.

The transcript needs at least one tagged entry, auto-discovered or answered, because the validator checks for it. On a repository with a manifest, RUNTIME is always one.

### What the validator checks

`forge validate` refuses a spec when an `[IMPLICIT_FACT:X]` tag uses a category outside the list, when an A-AUTO-NNN entry lacks its tag or its `[from <source>]` citation, or when the transcript has answers and none of them is tagged.

Then go on to the interview.
