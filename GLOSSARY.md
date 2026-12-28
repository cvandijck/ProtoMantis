# ProtoMantis Glossary

Visual, node-based design of geometry in Python

The domain terms used in code, docs, issues and conversation. Use these words; don't coin synonyms. Change an entry only when its domain meaning changes (see `docs/agents/domain.md`).

## Graphs

**Component**:
A building block that a graph can use: a Python function, a class or one of its methods, or a VTK class, with its inputs and outputs.
_Avoid_: block, operator

**Node**:
A component placed in a graph, with its own values and position.
_Avoid_: block, box

**Input**, **Output**:
What a node takes and what it gives. Together they are its **ports**.
_Avoid_: socket, pin, parameter

**Wire**:
A connection that carries the value of an output to an input.
_Avoid_: edge (an edge is a line of geometry), link

**Graph**:
Nodes and the wires between them, without loops. It is what a file holds.
_Avoid_: canvas (the canvas is where a graph is drawn), flow, script

**Library**:
All components that a graph can use, grouped by category.

## Results

**Result**:
What came out of a node when it last ran: its outputs, that it waits for an input, or an error.

**Geometry**:
Points, lines, faces or cells in space, as a VTK dataset.

**Preview**:
The drawing of a node's result in the 3D view. Each node can show or hide its own.
