# ADR 0003: The server owns the graph, Vue Flow draws it

- **Status:** Accepted
- **Date:** 2026-12-28
- **Deciders:** ProtoMantis developers
- **References:** `.claude/skills/protomantis/SKILL.md`, `GLOSSARY.md`

## Context

The canvas needs smooth dragging, zooming and wires in the browser, while the graph runs in Python. Two copies of the graph that both change would drift apart.

## Decision

- Vue Flow draws the canvas, through `trame-flow`.
- Every edit goes to `GraphController`, which checks it, runs what depends on it and sends the new state. The canvas replaces its nodes and wires by those of the server.
- Dragging a node or a slider moves in the browser at once; the server gets the position at the end, and slider values as fast as it answers.
- Undo keeps the document as it was before each edit.

## Consequences

- A refused wire never shows up, and every client shows the same graph.
- One server holds one graph: several people need a server each.
- The app depends on `trame-flow`, a young package. Only `graph_canvas.py` and `protomantis.js` touch it.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| Edit in the browser, send the result | Rules on wires and types would exist twice. |
| A canvas of our own in SVG | Much work for zooming, selection and wires that Vue Flow has. |
