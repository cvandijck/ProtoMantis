# ADR 0004: Components use VTK and NumPy directly, by introspection

- **Status:** Accepted
- **Date:** 2026-12-28
- **Deciders:** ProtoMantis developers
- **References:** `.claude/skills/protomantis/SKILL.md`, `GLOSSARY.md`

## Context

VTK has hundreds of sources and filters, and more with each release. NumPy has hundreds of functions. Writing a component for each by hand would never be complete, and each one written needs its own tests and documentation.

## Decision

- `vtk_components.py` finds the concrete algorithms, implicit functions, transforms and parametric functions, and reads their input ports, output ports and `Set`/`Get` pairs.
- A component is built when first used, so the app starts fast.
- Every run creates a new VTK object, so runs share nothing.
- `numpy_components.py` does the same for NumPy's functions, from their signatures.
- The package has no components that wrap VTK or NumPy. Its own ones only give or show values: sliders, a toggle, a vector and a panel.
- Transforms and implicit functions also get an input per method that takes only numbers, such as `RotateZ`, `Translate` and `Scale` of `vtkTransform`. They run in the order of VTK's headers, so a transform scales first, then turns, then moves. Filters don't get them: there, such methods mostly edit lists, such as `DeleteSeed`.
- A setting that takes `vtkPoints` or a `vtkMatrix4x4` takes a NumPy array, so that NumPy's results can go into VTK. This is one rule for every class, not a component.
- What the scan can't reach is solved in the scan, for all classes at once, or by a user's own `@component`.

## Consequences

- Upgrading VTK brings its new classes, and can rename or remove components that saved graphs use.
- Names, defaults and messages are those of VTK. Other methods outside `Set`/`Get` pairs are out of reach.
- Another order of moving and turning takes two `vtkTransformFilter` nodes in a row, or a 4 × 4 matrix.
- VTK's results can't go back into NumPy, and classes that only measure, such as `vtkMassProperties`, are left out, as they have no output.
- Classes that VTK deprecates are left out.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| Ready-made components around VTK and NumPy, with short names and good defaults | Easier to start with, but each is more code to test and document, and a second way to do the same. The first prototype had 40 and dropped them. |
| Generated Python code | Has to be regenerated and reviewed for each VTK release. |
