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
- The package has no components that wrap VTK or NumPy. Its own ones only give or show values: sliders, an angle, a toggle, a vector and a panel.
- Transforms and implicit functions also get an input per method that takes only numbers, such as `RotateZ`, `Translate` and `Scale` of `vtkTransform`. They run in the order of VTK's headers, so a transform scales first, then turns, then moves. Filters don't get them: there, such methods mostly edit lists, such as `DeleteSeed`.
- A setting that takes `vtkPoints` or a `vtkMatrix4x4` takes a NumPy array, so that NumPy's results can go into VTK. This is one rule for every class, not a component.
- Data objects, such as `vtkPolyData`, follow the same rule in both directions: each setting is an input and an output, as a NumPy array where it holds numbers. `vtkPointData` and `vtkCellData` read and set a named array. They change a copy, as other nodes use the same object.
- Cells, such as the polygons of a mesh, are a list of arrays with a row per cell. Each array holds neighbouring cells of the same size. Grouping all cells of a size would reorder them, and their data relies on the order.
- Conversion uses the adaptors that VTK ships and builds into its data objects (`vtkmodules.util.data_model`), not the older `numpy_interface.dataset_adapter`, which wraps each object in a second one. `vtk/arrays.py` adds the checks that they leave out: VTK repeats values that don't fit, and reads past the end for a cell on a missing point.
- Settings keep the order of VTK's headers, which start with the main ones. A class with more than seven shows the first four, and has the others under "More". What all functions, transforms or threaded image filters share, such as the number of threads, is under a heading with the name of that base class. An input that needs a wire always shows, and the Node tab keeps a changed one in view under its closed heading. No list says which settings matter per class.
- What the scan can't reach is solved in the scan, for all classes at once, or by a user's own `@component`.

## Consequences

- Upgrading VTK brings its new classes, and can rename or remove components that saved graphs use. Such a graph still opens: a stand-in keeps the node's values and wires, and shows what is missing.
- Names, defaults and messages are those of VTK. Other methods outside `Set`/`Get` pairs are out of reach.
- Another order of moving and turning takes two `vtkTransformFilter` nodes in a row, or a 4 × 4 matrix.
- Classes that only measure, such as `vtkMassProperties`, are left out, as they have no output.
- Cells are always a list of arrays, also when they all have the same size, so that the polygons of several meshes stay apart. A NumPy function runs once per array.
- A mesh in which the sizes alternate gives many short arrays, and a node runs for at most 2000. `vtkTriangleFilter` makes the cells alike.
- The cells of several meshes at once are lists in a list, which NumPy's functions refuse. They can go straight into another mesh.
- The first four settings are not always the most used ones: `Capping` of `vtkTubeFilter` is under "More". A pin puts any input on its node.
- Classes that VTK deprecates are left out.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| Ready-made components around VTK and NumPy, with short names and good defaults | Easier to start with, but each is more code to test and document, and a second way to do the same. The first prototype had 40 and dropped them. |
| Generated Python code | Has to be regenerated and reviewed for each VTK release. |
