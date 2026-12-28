# ADR 0002: The graph core knows neither VTK nor the UI

- **Status:** Accepted
- **Date:** 2026-12-28
- **Deciders:** ProtoMantis developers
- **References:** `.claude/skills/protomantis/SKILL.md`, `GLOSSARY.md`

## Context

A graph has to run in the app, in tests and later perhaps in a script or as exported code. Its rules, such as what connects to what and what runs again after an edit, are the same everywhere.

## Decision

- `graph/` holds ports, components, the graph, its evaluation and its file format, and imports neither VTK nor trame.
- A component is plain data with a `run` function. Python functions, NumPy functions and VTK classes all become one.
- A list wired into an input that takes one item runs the node per item; lists of different lengths repeat their last item.
- An error is the result of its node. The rest of the graph still runs.

## Consequences

- Graphs run without a browser or a server.
- A new source of components needs a function that builds components, and no change to the core.
- There are lists but no trees of lists, as Grasshopper has. Adding them would change the evaluation and the ports.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| Nodes as subclasses, one per component | Hundreds of VTK classes would each need one, and user functions a wrapper. |
| A dataflow library | Brings its own editor, file format or scheduler, and still needs the VTK part. |
