"""The library: every component that a graph can use, built when first asked for."""

import hashlib
import importlib.util
import logging
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import numpy as np
from vtkmodules.vtkCommonCore import vtkVersion

from protomantis.components import inputs
from protomantis.components.numpy_components import CATEGORY as NUMPY_CATEGORY
from protomantis.components.numpy_components import ICON as NUMPY_ICON
from protomantis.components.numpy_components import find_numpy_components
from protomantis.components.python_components import (
    build_class_components,
    build_function_component,
    find_component_info,
)
from protomantis.components.vtk_components import FUNCTION_CATEGORY, find_vtk_components
from protomantis.components.vtk_data_components import build_vtk_data_components
from protomantis.graph.component import Component

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class LibraryEntry:
    """What the library lists of a component before it is built."""

    id: str
    name: str
    category: str
    icon: str
    summary: str = ''


class ComponentLibrary:
    """Components by id. NumPy's and VTK's are many, so each is built on first use."""

    def __init__(self) -> None:
        self._entries: dict[str, LibraryEntry] = {}
        self._builders: dict[str, Callable[[], Component]] = {}
        self._components: dict[str, Component] = {}

    @property
    def entries(self) -> list[LibraryEntry]:
        return list(self._entries.values())

    def get_component(self, component_id: str) -> Component:
        """The component with this id.

        Raises:
            KeyError: If the library has no such component.
        """
        if component_id not in self._components:
            if component_id not in self._builders:
                raise KeyError(_describe_missing_component(component_id))
            self._components[component_id] = self._builders[component_id]()
        return self._components[component_id]

    def add_component(self, component: Component) -> None:
        self._components[component.id] = component
        self._entries[component.id] = LibraryEntry(
            id=component.id,
            name=component.name,
            category=component.category,
            icon=component.icon,
            summary=component.description.partition('\n')[0],
        )

    def add_builder(self, entry: LibraryEntry, build_component: Callable[[], Component]) -> None:
        """List a component that is built on first use."""
        self._entries[entry.id] = entry
        self._builders[entry.id] = build_component

    def add_module(self, module: ModuleType, prefix: str) -> int:
        """Add the functions and classes marked as components, and return how many there are."""
        components = []
        for name, target in vars(module).items():
            info = find_component_info(target)
            # An imported component belongs to the module that defines it
            if info is None or getattr(target, '__module__', None) != module.__name__:
                continue
            component_id = f'{prefix}.{name}'
            if isinstance(target, type):
                components += build_class_components(
                    target_class=target, component_id=component_id, info=info
                )
            else:
                components.append(
                    build_function_component(function=target, component_id=component_id, info=info)
                )
        for component in components:
            self.add_component(component)
        return len(components)


def _describe_missing_component(component_id: str) -> str:
    """Say what is missing, and what to do about it for a component of a person's own file."""
    source, _, name = component_id.partition('.')
    if source == 'user':
        file_name = name.partition('.')[0]
        return f'{name} is missing: is {file_name}.py loaded, with --components?'
    if source == 'vtk':
        return f'{name} is not in VTK {vtkVersion.GetVTKVersion()}'
    if source == 'numpy':
        return f'{component_id} is not in NumPy {np.__version__}'
    return f'There is no component {component_id}'


def load_module_from_file(path: Path) -> ModuleType:
    """Run a Python file and return it as a module, under a name that no package has."""
    digest = hashlib.sha1(str(path.resolve()).encode(), usedforsecurity=False).hexdigest()[:8]
    name = f'protomantis_user_{path.stem}_{digest}'
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f'{path} is not a Python file')
    module = importlib.util.module_from_spec(spec)
    # Type hints are looked up through sys.modules
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def build_library(component_paths: Iterable[Path] = ()) -> ComponentLibrary:
    """Build the library with the components of ``component_paths``: Python files or folders."""
    library = ComponentLibrary()
    library.add_module(module=inputs, prefix='inputs')

    for path in component_paths:
        files = sorted(path.glob('[!_]*.py')) if path.is_dir() else [path]
        for file in files:
            count = library.add_module(
                module=load_module_from_file(file), prefix=f'user.{file.stem}'
            )
            LOGGER.info('Loaded %d components from %s', count, file)

    for component_id, build_component in find_numpy_components().items():
        entry = LibraryEntry(
            id=component_id,
            name=component_id.replace('numpy.', 'np.', 1),
            category=NUMPY_CATEGORY,
            icon=NUMPY_ICON,
        )
        library.add_builder(entry=entry, build_component=build_component)
    for component in build_vtk_data_components():
        library.add_component(component)
    for component_id, (category, build_component) in find_vtk_components().items():
        entry = LibraryEntry(
            id=component_id,
            name=component_id.removeprefix('vtk.'),
            category=category,
            icon='mdi-function-variant' if category == FUNCTION_CATEGORY else 'mdi-cube',
        )
        library.add_builder(entry=entry, build_component=build_component)
    return library
