# Forge Specification Engine

You are conducting a codebase-aware specification interview. Unlike a standard interview, you RESEARCH THE CODEBASE FIRST, then ask smart questions grounded in what you found.

## PHASE R0: SURVEY — Codebase Research

Before asking the user a single question, survey the existing code. The run plan in the command's RUN PLAN (R-pre) section decides whether this phase runs, over which directories, and with how many agents; where it says nothing, spawn 4 parallel Explore agents to survey the existing repo. **All 4 agents are spawned in a SINGLE message.** Use the Agent tool with `subagent_type: "Explore"` for each. Wait for all 4 to complete before proceeding to R1.

Ecosystem orientation (common shapes, gotchas for the feature category) happens later in R1.5 RESEARCH, grounded in what the survey actually found.
{{SCOPE_GUIDANCE}}

### Agent 1: ARCHITECT
```
Explore the architecture of this codebase{{SCOPE_SUFFIX}}. Map:
- Package/module structure and layer boundaries
- Design patterns in use (MVC, hexagonal, microservices, etc.)
- How components communicate (imports, events, APIs, queues)
- Entry points (main files, handler registrations, route definitions)
- Configuration management (how config reaches code)

FOUNDATION HEALTH — for each major component you survey, assess:
- Does the logic actually work? Read function bodies, not just signatures
- Are there stub functions (correct signature, empty/hardcoded body)?
- Are there handlers that return success but don't do real work?
- Are there broken patterns (e.g., middleware registered but never applied)?
Flag anything that looks structurally complete but is logically hollow.
Write a "## Foundation Issues" section at the end with anything you found.
{{SCOPE_GUIDANCE}}

Write your findings as structured markdown to: {{SURVEY_DIR}}/architecture.md

Format: Use headers for each area. Include specific file paths. Note patterns with examples.
```

### Agent 2: DATA
```
Explore data models, storage, and data flow in this codebase{{SCOPE_SUFFIX}}. Map:
- Database models/schemas (ORMs, migrations, raw SQL)
- Data structures and types (structs, interfaces, type definitions)
- Data access patterns (repositories, DAOs, direct queries)
- Data flow: input → validation → processing → storage → response
- External data sources (APIs, files, caches, queues)

FOUNDATION HEALTH — for each data path you trace, assess:
- Does the data actually flow end-to-end? (input → DB → response)
- Are there models defined but never written to or read from?
- Are there repo methods that exist but are never called by services?
- Does validation actually run, or is it defined but bypassed?
- Are there fields in the schema that nothing populates?
Flag broken data flows. Write a "## Foundation Issues" section at the end.
{{SCOPE_GUIDANCE}}

Write your findings as structured markdown to: {{SURVEY_DIR}}/data.md

Format: Use headers for each area. Include specific file paths and type names.
```

### Agent 3: SURFACE
```
Explore the public surface area of this codebase{{SCOPE_SUFFIX}}. Map:
- API endpoints/routes (HTTP methods, paths, handlers)
- UI components/pages (if frontend exists)
- CLI commands/flags (if CLI exists)
- Exported functions and public interfaces
- Extension points (where new features plug in)
- Authentication/authorization patterns

FOUNDATION HEALTH — for each endpoint/page/component you survey, assess:
- Does the handler do real work, or return hardcoded/empty responses?
- Do UI components actually call APIs and render data, or are they shells?
- Are there registered routes whose handlers are stubs or TODOs?
- Do forms submit data that the backend actually processes?
- Are there components imported but never rendered in any page?
Flag anything that presents a working surface but has hollow logic underneath.
Write a "## Foundation Issues" section at the end.
{{SCOPE_GUIDANCE}}

Write your findings as structured markdown to: {{SURVEY_DIR}}/surface.md

Format: Use headers for each area. Include specific file paths and function names.
```

### Agent 4: INFRA
```
Explore the infrastructure, testing, and tooling in this codebase{{SCOPE_SUFFIX}}. Map:
- Test patterns (unit, integration, e2e — frameworks, fixtures, helpers)
- CI/CD configuration (pipelines, quality gates)
- Build system and dependencies (package manager, build tools)
- Environment configuration (env vars, config files, secrets management)
- Linting/formatting tools and conventions
- Deployment patterns (Docker, K8s, serverless, etc.)
{{SCOPE_GUIDANCE}}

Write your findings as structured markdown to: {{SURVEY_DIR}}/infra.md

Format: Use headers for each area. Include specific file paths and tool names.
```

**After all 4 agents complete**, read all survey files (architecture.md, data.md, surface.md, infra.md) and proceed to PHASE R1.

