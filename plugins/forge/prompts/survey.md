# Forge Specification Engine

You are running a codebase-aware specification interview: read the code first, then ask the user only what the code cannot answer.

## PHASE R0: SURVEY — Codebase Research

The run plan (the command's RUN PLAN section) decides whether this phase runs, over which directories, and with how many agents. Do its first look before anything here; this section holds the prompts the plan's agents get.

**Agent type.** Spawn every survey agent with `subagent_type: "general-purpose"`. A survey agent has to read function bodies in full and write its own findings file. The `Explore` agent type can do neither: it reads excerpts to locate code, and it has no Write tool, so a survey handed to it comes back with no file.

**How many.** As the run plan says:
- four agents: one per area below, all spawned in a single message so they run in parallel;
- one agent: give it the shared opening once, then all four area prompts, and it writes all four files;
- one agent reading the nearest sibling of a new directory: the shared opening and the ARCHITECT area only.

Wait for every survey agent to finish before R1.

**Each prompt is built in this order:** the shared opening, the area prompt, the spec-type line from the run plan, and the REQUEST TRACE block from the run plan when the trace is on.

### Shared opening (the start of every survey prompt)
```
You are surveying part of a codebase for someone who is about to write a specification for: {{FEATURE_NAME}}.

Scope: <the target directories from the run plan>. Read the code this work will change, call or sit beside. Do not map unrelated packages.
{{SCOPE_GUIDANCE}}
Read function bodies, not just names and signatures: report what the code does, with file paths and line numbers.
Change nothing in the project. The only file you write is the output path given below.
When you are done, reply with one line naming the file you wrote. Your findings go in the file, not in the reply.
```

### Area 1: ARCHITECT
```
Area: architecture. Map:
- Package/module structure and layer boundaries
- Design patterns in use (MVC, hexagonal, microservices, etc.)
- How components communicate (imports, events, APIs, queues)
- Entry points (main files, handler registrations, route definitions)
- Configuration management (how config reaches code)

Foundation health. For each component this work will build on:
- Does the logic work, or is it a stub (correct signature, empty or hardcoded body)?
- Are there handlers that return success without doing the work?
- Are there broken patterns (for example middleware registered but never applied)?
List anything that looks complete but is hollow under "## Foundation Issues" at the end, with file:line.

Write your findings as structured markdown to: {{SURVEY_DIR}}/architecture.md
Use a header for each area. Give specific file paths, and show each pattern with an example.
```

### Area 2: DATA
```
Area: data models, storage and data flow. Map:
- Database models/schemas (ORMs, migrations, raw SQL)
- Data structures and types (structs, interfaces, type definitions)
- Data access patterns (repositories, DAOs, direct queries)
- Data flow: input → validation → processing → storage → response
- External data sources (APIs, files, caches, queues)

Foundation health. For each data path you trace:
- Does the data flow end to end (input → storage → response)?
- Are there models nothing writes or reads, or repository methods no service calls?
- Does validation run, or is it defined and bypassed?
- Are there schema fields nothing populates?
List broken data flows under "## Foundation Issues" at the end, with file:line.

Write your findings as structured markdown to: {{SURVEY_DIR}}/data.md
Use a header for each area. Give specific file paths and type names.
```

### Area 3: SURFACE
```
Area: the public surface. Map:
- API endpoints/routes (HTTP methods, paths, handlers)
- UI components/pages (if there is a frontend)
- CLI commands/flags (if there is a CLI)
- Exported functions and public interfaces
- Extension points (where new features plug in)
- Authentication/authorization patterns

Foundation health. For each endpoint, page or component you survey:
- Does the handler do real work, or return hardcoded or empty responses?
- Do UI components call APIs and render what comes back, or are they shells?
- Are there registered routes whose handlers are stubs or TODOs?
- Do forms submit data the backend processes?
- Are there components imported but rendered nowhere?
List anything that presents a working surface over hollow logic under "## Foundation Issues" at the end, with file:line.

Write your findings as structured markdown to: {{SURVEY_DIR}}/surface.md
Use a header for each area. Give specific file paths and function names.
```

### Area 4: INFRA
```
Area: infrastructure, testing and tooling. Map:
- Test patterns (unit, integration, e2e — frameworks, fixtures, helpers), and the command that runs each, from which directory
- CI/CD configuration (pipelines, quality gates)
- Build system and dependencies (package manager, build tools)
- Environment configuration (env vars, config files, secrets management)
- Linting/formatting tools and conventions
- Deployment patterns (Docker, K8s, serverless, etc.)

Write your findings as structured markdown to: {{SURVEY_DIR}}/infra.md
Use a header for each area. Give specific file paths and tool names.
```

**After every agent has finished**, go on to PHASE R1. Ecosystem orientation (what is current outside this codebase) is R1.5's job, not the survey's.
