# Changelog
What changed for users of ProtoMantis, by release. The headings are those of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and [docs/releasing.md](https://github.com/cvandijck/protomantis/blob/main/docs/releasing.md) says how the version numbers are chosen.

<!--
Releasing (docs/releasing.md): rename "## [Unreleased]" to "## [X.Y.Z] - YYYY-MM-DD", drop its
empty subsections, start a new "## [Unreleased]" from this template above it, and update the
links at the end of the file.
-->

## [Unreleased]
### Added

### Changed

### Deprecated

### Removed

### Fixed

### Security

## [0.3.0] - 2026-12-31
### Added
- Your browser keeps the open graph after every change. It comes back when you reload the page, open it again later or restart ProtoMantis, also in Docker. A graph file on the command line goes first. The kept graph stays in that one browser: save it to a file to share it or to have a copy.
- Ctrl+S saves the graph, and in Chrome and Edge it goes to the same file each time: the one you opened, or the one you picked at the first save. Ctrl+Shift+S, or "Save as…", picks another. A graph opened from the command line is saved to that file in every browser. Otherwise, Firefox and Safari still download a file per save.
- A dot after the name of the graph shows that it has changes that are not in a file yet.
- Undo takes back a new name of the graph.
- A graph opens when some of its components are missing, such as those of a Python file that is not loaded, or a class that your version of VTK lacks. Their nodes show an error with what is missing, and the rest of the graph runs. They keep their values and wires, also when you save. Before, the whole file was refused.

### Changed
- Graphs are saved as YAML, which is easier to read, edit and compare: a wire is one line, and so are the values of a node. JSON files from earlier versions still open, and Ctrl+S keeps them JSON.

### Fixed
- Nodes that you moved stay in place when you reload the page. They went back to where they were before the drag, unless another change to the graph came after it.
- In Docker, a page no longer stays on the splash screen when you open it while the container starts, or while someone else opens or closes the app.

## [0.2.0] - 2026-12-30
### Added
- How to cite ProtoMantis: in the README, and behind the "Cite this repository" button on GitHub.
- Drag either end of a wire to another port to move it, or drop it on an empty part of the canvas to remove it. A drag from a wired input now picks up its wire; the end at an output moves by the bit of wire next to the port, as a drag from the output itself still starts a new wire.
- Buttons on the canvas to zoom in, zoom out and fit the whole graph.
- Type the exact value of a slider on its node, and set its minimum, maximum and step there: the arrow on the node unfolds them, with ports to wire them.
- Set an angle with a dial. Press the small one next to the number and it opens large: it turns by 15 degrees, or by one degree when you move farther out. The new Angle component has a dial of its own, to wire into any input.
- Press on a number and move sideways to change it, on a node or in the Node tab, also for each coordinate of a vector. A click still lets you type.
- Inputs with a known range, such as `TipLength` of `vtkArrowSource`, have a slider on the node, next to the field to type in.

### Changed
- ProtoMantis is now under the Apache License 2.0; version 0.1.0 was under the MIT license. You can still use it commercially. Whoever passes it on, or something made from it, includes the credit in the new `NOTICE` file and says which files they changed.
- A number typed beyond the limits of its input changes to the nearest limit, and a whole-number input rounds it. The field used to keep showing what was typed, while VTK and the sliders used the limit. In your own components, `Limits` now holds for typed numbers too.
- Angles, such as `FeatureAngle` and `RotateX`, have a dial in place of a slider.
- Pinching on a trackpad zooms the canvas about ten times as fast on Windows and Linux, so that it follows the fingers.
- The `:main` image on Docker Hub is rebuilt after every merge, no longer once a night.

### Fixed
- The selected node is on top in the 3D view where it shares a place with other geometry, such as a polygon in the face of its own extrusion.
- A slider shows the value it gives when its range is wired or no longer holds the value it had.
- The name of the graph lines up with the app's title in the title bar.
- The line between the graph and the 3D view can be dragged to share the room between them.
- Double-clicking a value on a node selects it. It opened the search for components; that now opens only on an empty part of the canvas.

## [0.1.0] - 2026-12-29
### Added
- A web app to design geometry with a graph of components: a canvas, a panel for the selected node and a live 3D view, in a dark and a light theme.
- Choose the accent color in the title bar: pink, lime, amber, green, blue or purple. The logo and the browser tab's icon take shades of it, and your browser remembers it. `PROTOMANTIS_DEFAULT_ACCENT` sets the color for a first visit.
- Components straight from NumPy's functions and VTK's sources, filters and functions, with sliders and a panel for values. NumPy arrays go into the VTK settings that take points or a matrix, and `vtkTransform` moves, turns and scales.
- Open VTK's data objects, such as `vtkPolyData` and `vtkImageData`: change their points, cells and named arrays with NumPy, or build them from arrays. Polygons are a list of arrays, one per run of the same size.
- `--components` adds your own Python functions and classes, marked with `@component`.
- Nodes show the values of their inputs, to edit in place. They start with the main settings of a VTK class and unfold to show the rarely used ones. Ports and wires have the color of the kind of value they carry.
- Lists run a node once per item.
- A Docker image that gives every browser session its own graph and needs no internet access.
- Install from PyPI: `uvx protomantis` runs the app, `pip install protomantis` adds it to an environment.
- Undo and redo, saving and opening graphs as JSON, and four examples.
- A splash screen while the app loads: the mantis of the logo folds its forelegs and strikes, in your own theme and accent. When the connection to the server closes, the page says so and offers to reload.
- The Docker image is on Docker Hub too, as `christophevd/protomantis`. `:main` there has the latest changes, rebuilt every night.

### Changed
- **Breaking:** the app now runs in the browser, on trame. The PyQt prototype is gone; start the new app with `protomantis`.
- New solid icons that each stand for one thing. The view buttons show the side of a cube you will look at, the projection button shows which projection is on, and a bin removes a node.
- The isometric view looks from the corner where X, Y and Z are all positive, so it shows the sides that the X, Y and Z buttons turn to.

### Fixed
- On a phone, all buttons of the title bar fit on the screen. The graph, accent and theme buttons fell off it.

[Unreleased]: https://github.com/cvandijck/protomantis/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/cvandijck/protomantis/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/cvandijck/protomantis/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/cvandijck/protomantis/releases/tag/v0.1.0
