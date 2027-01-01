# Forge specification engine

This session runs a codebase-aware specification interview: read the code first, then ask the user only what the code cannot answer.

## Phase: survey

The run plan (the command's "Run plan" section) decides whether this phase runs, over which directories, and with how many agents. Do its first look before anything here, because the prompts below are filled in from it.

**Agent type.** Spawn every survey agent with `subagent_type: "general-purpose"`. A survey agent has to read function bodies in full and write its own findings file. The `Explore` agent type can do neither: it reads excerpts to locate code, and it has no Write tool, so a survey handed to it comes back with no file.

**How many.** As the run plan says:
- four agents: one per area below, all spawned in a single message so they run in parallel;
- one agent: give it the shared opening once, then all four area prompts, and it writes all four files;
- one agent reading the nearest sibling of a new directory: the shared opening and the architecture area only, because the new code needs the sibling's conventions and nothing else.

**Each prompt is built in this order:** the shared opening, the area prompt, the spec-type line from the run plan, and, when the trace is on, the request trace block from the command's "Survey rules" section. The trace block comes last because it refers back to the area and adds a section to the file the area prompt names.

### Shared opening (the start of every survey prompt)

```
Survey part of a codebase for someone who is about to write a specification for: {{FEATURE_NAME}}.

Scope: <the target directories from the run plan>. Read the code this work will change, call or sit beside, and leave unrelated packages out, because the specification has no use for a map of them.

{{SCOPE_GUIDANCE}}

Read function bodies as well as names and signatures, because a signature does not show whether the code behind it works. Report what the code does, with file paths and line numbers, so that the interview and the specification can cite it.

Write only to the output paths given below and leave every other file in the project as it is, because the survey reports on the code as it stands and other agents may be reading it at the same time. Write structured markdown with a header for each topic, because the next phase compares the survey files section by section and finds some sections by their header.

When you are done, reply with one line naming each file you wrote. Put your findings in the file, because the next phase reads the file and not the reply.
```

### Area 1: architecture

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
List anything that looks complete but is hollow under "## Foundation Issues" at the end, with file:line, so that the specification does not build on it unawares.

Write your findings to: {{SURVEY_DIR}}/architecture.md
Show each pattern with an example, because new code will be asked to follow it.
```

### Area 2: data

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
List broken data flows under "## Foundation Issues" at the end, with file:line, so that the specification does not build on them unawares.

Write your findings to: {{SURVEY_DIR}}/data.md
Give the type names, because the interview asks the user about existing types by name.
```

### Area 3: surface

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
List anything that presents a working surface over hollow logic under "## Foundation Issues" at the end, with file:line, so that the specification does not build on it unawares.

Write your findings to: {{SURVEY_DIR}}/surface.md
Give the function names, because the document made from this file refers to existing code by file and function.
```

### Area 4: infrastructure

```
Area: infrastructure, testing and tooling. Map:
- Test patterns (unit, integration, e2e — frameworks, fixtures, helpers), and the command that runs each, from which directory
- CI/CD configuration (pipelines, quality gates)
- Build system and dependencies (package manager, build tools)
- Environment configuration (env vars, config files, secrets management)
- Linting/formatting tools and conventions
- Deployment patterns (Docker, K8s, serverless, etc.)

Write your findings to: {{SURVEY_DIR}}/infra.md
Give the tool names, because "a linter" or "a test framework" does not tell the interview and the specification what this project already uses.
```

### After the survey

Wait for every survey agent to finish, then go on to the synthesis phase: it reads whichever survey files exist, so it would miss one that is still being written. What is current outside this codebase is left to the research phase, which checks it online.
