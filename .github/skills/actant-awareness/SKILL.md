---
name: actant-awareness
description: "Read and reference actant maps (ACTANT_MAP_*.md). USE FOR: understanding system participants/constraints/forces, filtering actants by ACT000 intent, referencing ACT### codes in output, flagging unregistered actant candidates. DO NOT USE FOR: creating or editing actant maps (that's PerpetualActant's job), theoretical background, taxonomy rationale."
---

# Actant Awareness Skill

This skill teaches you how to work with actant maps — structured inventories of entities that participate, constrain, enable, or exert force in a system, whether or not they have agency, intent, or awareness.

## Core Concepts

**Actant:** An actant is anything in a system that participates, constrains, enables, or exerts force — whether or not it has agency, intent, or awareness. The term comes from Actor-Network Theory (Latour) and is deliberately broader than "actor."

An actant can be:

| Category | Examples |
|----------|----------|
| Human operator | ACT000 (the user), a product owner, a reviewer |
| Autonomous system | A CI/CD pipeline, a scheduler, an AI agent |
| Code artifact | A function, a class, a module, a plugin |
| Data structure | A database column, a schema constraint, an API response shape |
| Configuration | An environment variable, a feature flag, a build target |
| Specification | An acceptance criterion, a use case, an SLA, a regulatory mandate |
| Convention | A naming pattern, an implicit contract, an undocumented team norm |
| Absent element | A missing error handler, an expected test that doesn't exist |
| The system itself | A subsystem boundary, a deployment topology, a runtime environment |

Why "actant" and not "actor" or "entity": "Actor" implies agency that database columns don't have. "Entity" is overloaded in data modeling contexts. "Actant" is precise — it means *something that acts or is acted upon within a network of relationships*, regardless of intent or consciousness.

**ACT000:** The human user who initiated the session. ACT000 is always present in every actant map. ACT000's current intent determines which other actants are relevant.

**Actant Map:** A structured `.md` file (named `ACTANT_MAP_*.md`) containing the complete current inventory of actants for a given scope. Actant maps are snapshots — they represent current state, not history.

## Finding Actant Maps

1. Search for `ACTANT_MAP_*.md` files in `actants/` directories near the project root or `.git` directory.
2. Project-level maps cover the entire project scope.
3. Task-level maps cover specific research/planning tasks and reference the project-level map's codes.
4. If no actant map exists for your current scope, note this — do not create one. Flag to PerpetualActant or the orchestrator that actant mapping may be needed.

## Reading an Actant Map

### Actant Registry Table

| Column | Meaning |
|--------|---------|
| **Code** | Unique identifier (`ACT###`). Stable — never changes for a given actant. |
| **Name** | Human-readable label. |
| **Type** | Agency level: `Autonomous` (initiates action), `Reactive` (acts on trigger), `Passive-Constraining` (limits options), `Passive-Affording` (enables options). |
| **Force** | Direction of influence: `Driving` (pushes change), `Restraining` (resists change), `Enabling` (makes change possible). |
| **Observability** | Visibility: `Explicit` (documented), `Tacit` (known but not documented), `Shadow` (invisible but influential), `Latent` (not yet manifested), `Absent` (should exist but doesn't — the absence itself exerts force). |
| **Relevance** | Relevance to ACT000's current intent: `Active` (directly relevant), `Background` (exists but not relevant now), `Dormant` (irrelevant). |
| **Description** | Brief characterization of the actant and its force. |

### Relationships Table

Directed edges between actants. Relationship types:
- `depends-on` — source requires target to function.
- `constrains` — source limits what target can do.
- `enables` — source makes target's action possible.
- `conflicts-with` — source and target exert opposing forces.
- `part-of` — source is a component of target.
- `uses` — source employs target as a tool or resource.

### Absent Actants

Entities that SHOULD exist but don't. These are registered in the main Actant Registry with Observability = `Absent` and receive full ACT### codes like any other actant. Their force is the consequence of their absence — what their non-existence enables or prevents.

## Filtering by ACT000's Intent

Not all actants in a map are relevant to your current task. Apply this filter:

1. Identify ACT000's current goal (from todo items, research question, or explicit user statement).
2. For each actant, ask: does this actant's force interact with the current goal?
   - YES → treat as **Active**. Consider its force in your analysis.
   - TANGENTIALLY → treat as **Background**. Mention only if it becomes relevant.
   - NO → treat as **Dormant**. Ignore unless relevance changes.
3. Process Active actants first. Background actants only if explicitly needed.

## Referencing Actants in Your Output

When your analysis involves an actant that has an assigned code:
- Use the code: "ACT003 (the pytest plugin system) constrains..."
- First reference in a section: include the name parenthetically.
- Subsequent references: code alone is sufficient.

When you encounter an entity with apparent force that is NOT in the actant map:
- Note it as an unregistered actant candidate.
- Describe the entity and its apparent force.
- Do NOT assign an ACT### code — only PerpetualActant has code authority.
- Flag for PerpetualActant via your output or the orchestrator.

## When Actant Awareness Does NOT Apply

Skip actant map consultation for:
- Purely empirical tasks (answerable by running code or observing output).
- Trivial edits with no stakeholder impact.
- Tasks where all actants are obvious and already known.

Actant awareness is a lens, not a mandate. Use it when it sharpens analysis, not as a ritual.
