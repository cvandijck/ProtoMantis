---
name: protomantis
description: "ProtoMantis architecture: where each concern lives and how the parts depend on each other. USE FOR: adding a module or feature; finding the file that owns a piece of behavior; checking a package boundary."
---

# ProtoMantis

Visual, node-based design of geometry in Python

Keep this file in step with the code: a pull request that adds or moves a module that owns a concern updates the table below (see "Docs" in `docs/agents/pull-requests.md`).

## Where things live

All paths are under `src/protomantis/` unless noted.

| Concern | File |
|---|---|
| Version, from git tags through setuptools-scm (`_version.py` is generated) | `__init__.py` |
| Console entry point: arguments, logging setup, exit codes (`python -m protomantis`) | `__main__.py` |
| Logging: the package's loggers at one level, other libraries at another (`configure_logging`) | `logging.py` |
| Ports: the kinds of values, what connects to what, conversion, lists | `graph/ports.py` |
| What a component is: inputs, outputs, how to run it | `graph/component.py` |
| Nodes and wires, without loops | `graph/graph.py` |
| Running a graph: only what changed, once per item of a list, errors per node | `graph/evaluation.py` |
| The file format of a graph, in YAML; it reads JSON too | `graph/document.py` |
| Components from Python functions and classes (`@component`) | `components/python_components.py` |
| Components from NumPy functions, and from VTK classes by introspection | `components/numpy_components.py`, `components/vtk_components.py` |
| VTK's data objects as components: their points, cells and named arrays, to NumPy and back | `components/vtk_data_components.py` |
| NumPy arrays in and out of VTK's classes, on VTK's own adaptors, with checks | `vtk/arrays.py` |
| The app's own components: sliders, angle, toggle, vector, panel | `components/inputs.py` |
| All components, built on first use; loading component files | `components/library.py` |
| The VTK renderer, camera and axes | `vtk/engine.py` |
| Any value to something the 3D view can draw | `vtk/preview.py` |
| VTK errors as exceptions | `vtk/errors.py` |
| The app: composition, settings (`PROTOMANTIS_*`), shared state | `app/app.py`, `app/config.py`, `app/state.py` |
| Edits of the graph; the camera and the theme | `app/controller/graph.py`, `app/controller/view.py` |
| Undo and redo; the file that each graph is saved to (`GraphFile`) | `app/history.py` |
| Nodes as the browser gets them; previews as actors | `app/node_view.py`, `app/scene.py` |
| Page, widgets, styles, browser script | `app/ui/layout.py`, `app/ui/components/`, `app/ui/assets/` |
| The splash screen, and the screen for a closed connection | `app/ui/splash.py` |
| The themes, the accents and the error color; the logo and its loading animation, in shades of the accent | `app/ui/themes.py`, `app/ui/logo.py` |
| Example graphs (generated) | `scripts/build_examples.py`, `data/examples/` |
| The README's logo (generated from the app's) | `scripts/build_readme_logo.py`, `docs/images/logo-*.svg` |
| Errors that end the console script with an exit code (`CodedError`) | `exceptions.py` |
| Files shipped with the package (`get_resource_path`) | `resources.py`, `data/` |
| The Docker image: Apache, the launcher of a process per browser session, and its test (ADR 0005) | `Dockerfile`, `docker/`, `tests/docker_tests/` |
| Release notes from `CHANGELOG.md`, the release gate | `scripts/changelog_section.py` |

## Package boundaries

- `graph/` imports neither VTK nor trame (ADR 0002).
- No component wraps a VTK class or a NumPy function: graphs use the scanned ones. Improve the scan instead (ADR 0004).
- `components/` and `vtk/` import `graph/` at most, never `app/`.
- `app/controller/` imports no widgets from `app/ui/`, only the theme colors; the widgets call the controllers through the protocols in `app/ui/actions.py`.
- Geometry reaches the browser only through `build_preview`, which gives it cells that the 32-bit VTK there can read.

## Styling

- Colors, sizes and spacing are tokens in `app/ui/assets/css/variables.css`; no other file holds a raw color.
- The accent color means state: selected, active or on. The `--color-kind-*` colors mean the kind of value of a port or wire, and are softer than every accent. Hairlines separate parts, not shadows or fills.
- Icons are the solid style of the icon set in the `branding:button-icons` skill: Material Design Icons, and the set's own drawings in `app/ui/assets/icons/`, named with `get_own_icon`. A toggle keeps one icon and takes the accent while on; the eye, and the projection, which fills the current one of two, change theirs.
- Every icon button is an `ActionButton`, so it has a tooltip and an accessible name.

## Checks

`make test` runs the suite without slow tests, `make test-quiet` the same with short output, `make test-all` with them, and `make pre-commit` runs Ruff, ty and the file hooks.
