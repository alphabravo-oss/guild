
## PHASE R1.75: IMPLICIT-FACT EXTRACTION — no survey

There is no reality document to read the environment from, so the facts a builder needs about it come from the user. Ask only the ones that bear on this request.

### The categories (closed vocabulary)

DEPLOYMENT (where it runs), SCALE (request rate, data size, users), RUNTIME (language and version), FRAMEWORK_VERSION (major dependency versions), SECURITY (compliance regime, public or internal), NETWORK (online, offline-first, air-gapped, multi-region), and OTHER (name the actual category in the entry body).

### Procedure

1. Pick the categories whose answer would change a requirement or an acceptance criterion of this feature. For something new that is usually RUNTIME and DEPLOYMENT, plus any the request itself raises. A category with no bearing on the request is not asked.
2. Ask them at the start of R2. One AskUserQuestion call takes up to four questions, so they fit in one call, or two when more than four bear. Each is a question of its own with 2 to 4 concrete options phrased for this feature.
3. Record each one separately with `forge answer` (R2 rule 8): its own question, its own options, the user's answer verbatim, and `[IMPLICIT_FACT:CATEGORY]` in `"tags"`. If the user declines one, record it with the body "User declined to specify [IMPLICIT_FACT:CATEGORY]".
4. Then go on with the interview.

The validator refuses a spec whose transcript has answers and none tagged `[IMPLICIT_FACT:CATEGORY]`, so at least one category is always asked.
