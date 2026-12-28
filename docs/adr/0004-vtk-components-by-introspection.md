# ADR 0004: VTK components come from introspection

- **Status:** Accepted
- **Date:** 2026-12-28
- **Deciders:** ProtoMantis developers
- **References:** `.claude/skills/protomantis/SKILL.md`, `GLOSSARY.md`

## Context

VTK has hundreds of sources and filters, and more with each release. Writing a component for each by hand would never be complete.

## Decision

- `vtk_components.py` finds the concrete algorithms, implicit functions, transforms and parametric functions, and reads their input ports, output ports and `Set`/`Get` pairs.
- A component is built when first used, so the app starts fast.
- Every run creates a new VTK object, so runs share nothing.
- Common operations also get a ready-made component in `geometry.py`, with a short name and good defaults.

## Consequences

- Upgrading VTK brings its new classes, and can rename or remove components that saved graphs use.
- Names, defaults and messages are those of VTK. Methods outside `Set`/`Get` pairs are out of reach.
- Classes that VTK deprecates are left out.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| A hand-written list of VTK classes | Clearer, but small. The ready-made components serve this need. |
| Generated Python code | Has to be regenerated and reviewed for each VTK release. |
