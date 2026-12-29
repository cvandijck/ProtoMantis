# ProtoMantis

<p>
  <a href="https://github.com/cvandijck/protomantis/actions/workflows/test.yaml"><img alt="CI" src="https://github.com/cvandijck/protomantis/actions/workflows/test.yaml/badge.svg?branch=main"></a>
  <a href="https://github.com/cvandijck/protomantis/actions/workflows/weekly.yaml"><img alt="Weekly" src="https://github.com/cvandijck/protomantis/actions/workflows/weekly.yaml/badge.svg?branch=main"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-blue">
  <img alt="Status: alpha" src="https://img.shields.io/badge/status-alpha-orange">
</p>

Visual, node-based design of geometry in Python. Place components on a canvas, wire them together, change a value and see the geometry follow in the 3D view. The components come from [NumPy](https://numpy.org), from [VTK](https://vtk.org) and from your own Python functions and classes.

![The twisted tower example: the graph on the left, its geometry on the right](docs/images/twisted-tower.png)

ProtoMantis is a prototype: expect the file format and the component names to change.

## Getting started

You need [uv](https://docs.astral.sh/uv/). From a clone of this repository:

```console
uv run protomantis                                         # opens http://localhost:8080
uv run protomantis graph.json                              # opens a saved graph
uv run protomantis --components examples/my_components.py  # adds your own components
```

The 3D view runs in the browser, on VTK's WebAssembly build. The first start downloads it from gitlab.kitware.com; without access to that site, unpack the build in a folder and point `VTK_WASM_DIR_OVERRIDE` at it.

To run it in Docker, with a graph of its own for every browser: [docs/docker.md](docs/docker.md).

| To | Do |
|---|---|
| Add a component | Double-click the canvas and type, or pick one in the Components tab |
| Connect | Drag from an output to an input; a new wire replaces the one before |
| Change a value | Type it on the node or drag its slider, or select the node and use the Node tab |
| See a node's other inputs | Press the row at the bottom of the node; the pin in the Node tab keeps one on the node |
| Hide or show a result in the 3D view | Press the eye on its node |
| Delete, duplicate, undo, redo | Delete, Ctrl+D, Ctrl+Z, Ctrl+Shift+Z |

A list wired into an input that takes one value runs the node once per item: a range of ten numbers into the radius of a sphere gives ten spheres.

## Your own components

Mark a function or a class, and start with `--components` and the file, or a folder of files:

```python
from typing import Annotated

from protomantis.components.python_components import Limits, component


@component(category='My components')
def add_margin(size: float, margin: Annotated[float, Limits(0, 10)] = 1.0) -> float:
    """Room on both sides."""
    return size + 2 * margin
```

Parameters become inputs, with an editor that fits the type hint, and the return value becomes the output; a `NamedTuple` gives an output per field. A class gives a component that builds it, one that reads its properties, and one per public method. See [examples/my_components.py](examples/my_components.py).

A component file is Python that runs on your computer, and some VTK components read files: open only component files that you trust, and keep the app on `localhost`, its default, as it has no sign-in.

## Development

You need [uv](https://docs.astral.sh/uv/) and `make`.

```console
make install   # environment, project and pre-commit hooks
make test      # tests without the slow ones; make test-all runs them too, make test-quiet prints less
make pre-commit
make help      # every task
```

- How code is written: [CODING_STANDARDS.md](CODING_STANDARDS.md)
- How issues, branches, commits and pull requests work, for people and agents: [AGENTS.md](AGENTS.md)
- The agent workflow uses the `mattpocock-skills` Claude Code plugin: `claude plugins install mattpocock-skills`
- Versions and releases: [docs/releasing.md](docs/releasing.md)
- Domain terms and decisions: [GLOSSARY.md](GLOSSARY.md), [docs/adr/](docs/adr/)

## License

MIT; see [LICENSE](LICENSE).
