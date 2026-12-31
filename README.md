<!-- PyPI shows this file too: write links and images as full URLs, since relative ones break there. -->

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/cvandijck/protomantis/main/docs/images/logo-dark.svg">
    <img alt="ProtoMantis" src="https://raw.githubusercontent.com/cvandijck/protomantis/main/docs/images/logo-light.svg" width="200">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/cvandijck/protomantis/actions/workflows/test.yaml"><img alt="CI" src="https://github.com/cvandijck/protomantis/actions/workflows/test.yaml/badge.svg?branch=main"></a>
  <a href="https://github.com/cvandijck/protomantis/actions/workflows/weekly.yaml"><img alt="Weekly" src="https://github.com/cvandijck/protomantis/actions/workflows/weekly.yaml/badge.svg?branch=main"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-blue">
  <img alt="Status: alpha" src="https://img.shields.io/badge/status-alpha-orange">
</p>

Visual, node-based design of geometry in Python. Place components on a canvas, wire them together, change a value and see the geometry follow in the 3D view. The components come from [NumPy](https://numpy.org), from [VTK](https://vtk.org) and from your own Python functions and classes.

![The twisted tower example: the graph on the left, its geometry on the right](https://raw.githubusercontent.com/cvandijck/protomantis/main/docs/images/twisted-tower.png)

ProtoMantis is a prototype: expect the file format and the component names to change.

## Getting started

You need [uv](https://docs.astral.sh/uv/):

```console
uvx protomantis        # opens http://localhost:8080
```

Or install it in an environment of your own, with Python 3.12 or later: `pip install protomantis`.

For the latest changes, run it from a clone of this repository:

```console
uv run protomantis                                         # opens http://localhost:8080
uv run protomantis graph.yaml                              # opens a saved graph
uv run protomantis --components examples/my_components.py  # adds your own components
```

The 3D view runs in the browser, on VTK's WebAssembly build. The first start downloads it from gitlab.kitware.com; without access to that site, unpack the build in a folder and point `VTK_WASM_DIR_OVERRIDE` at it.

To run it in Docker, with a graph of its own for every browser: [docs/docker.md](https://github.com/cvandijck/protomantis/blob/main/docs/docker.md).

| To | Do |
|---|---|
| Find your way on the canvas | Drag it to move and scroll to zoom, or use the buttons in its corner to zoom and to fit the whole graph |
| Add a component | Double-click the canvas and type, or pick one in the Components tab |
| Connect | Drag from an output to an input; a new wire replaces the one before |
| Move or remove a wire | Drag it off its input to another one, or to an empty part of the canvas to remove it; the other end moves by the bit of wire next to the output |
| Change a value | Type it on the node, drag its slider or drag sideways on the number, or select the node and use the Node tab |
| Set an angle | Press the dial next to the number and turn it, or wire in an Angle node |
| Set the range and step of a slider | Press the arrow on its node |
| See a node's other inputs | Press the row at the bottom of the node; the pin in the Node tab keeps one on the node |
| Hide or show a result in the 3D view | Press the eye on its node |
| Delete, duplicate, undo, redo | Delete, Ctrl+D, Ctrl+Z, Ctrl+Shift+Z |
| Save, save as another file | Ctrl+S, Ctrl+Shift+S |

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

Parameters become inputs, with an editor that fits the type hint, and the return value becomes the output; a `NamedTuple` gives an output per field. A class gives a component that builds it, one that reads its properties, and one per public method. See [examples/my_components.py](https://github.com/cvandijck/protomantis/blob/main/examples/my_components.py).

A component file is Python that runs on your computer, and some VTK components read files: open only component files that you trust, and keep the app on `localhost`, its default, as it has no sign-in.

## Development

You need [uv](https://docs.astral.sh/uv/) and `make`.

```console
make install   # environment, project and pre-commit hooks
make test      # tests without the slow ones; make test-all runs them too, make test-quiet prints less
make pre-commit
make help      # every task
```

- How code is written: [CODING_STANDARDS.md](https://github.com/cvandijck/protomantis/blob/main/CODING_STANDARDS.md)
- How issues, branches, commits and pull requests work, for people and agents: [AGENTS.md](https://github.com/cvandijck/protomantis/blob/main/AGENTS.md)
- Versions and releases: [docs/releasing.md](https://github.com/cvandijck/protomantis/blob/main/docs/releasing.md)
- Domain terms and decisions: [GLOSSARY.md](https://github.com/cvandijck/protomantis/blob/main/GLOSSARY.md), [docs/adr/](https://github.com/cvandijck/protomantis/tree/main/docs/adr)

The agent workflow uses the [`way-of-working`](https://github.com/cvandijck/agent-skills) Claude Code plugin. Install it once per computer; it brings the `mattpocock-skills` plugin along:

```console
claude plugin marketplace add cvandijck/agent-skills
claude plugin install way-of-working@cvandijck
```

For cloud sessions, turn on `way-of-working`, `general` and `mattpocock-skills` in your claude.ai account instead. [Install](https://github.com/cvandijck/agent-skills#install) says how, and what to do when the install warns that `mattpocock-skills` is missing.

## Citation

If you use ProtoMantis in research or a publication, please cite it, with the version you used:

```bibtex
@software{protomantis,
  author = {Van Dijck, Christophe},
  title  = {{ProtoMantis}: Visual, node-based design of geometry in {Python}},
  year   = {2026},
  url    = {https://github.com/cvandijck/protomantis}
}
```

## License

Copyright 2023 Christophe Van Dijck. Apache License 2.0; see [LICENSE](https://github.com/cvandijck/protomantis/blob/main/LICENSE). You may use, change and share ProtoMantis, also commercially. When you pass it on, or something made from it, include the license and the credit in [NOTICE](https://github.com/cvandijck/protomantis/blob/main/NOTICE), and say which files you changed.
