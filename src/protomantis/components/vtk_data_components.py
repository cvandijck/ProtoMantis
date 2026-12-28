"""Components that open VTK's data objects: their parts go out to NumPy and come back changed.

A data object has settings with a ``Set`` and a ``Get``, as VTK's filters do. Its component gives
what each one gets, and sets on a copy of the object what is wired in. ADR 0004 has the reasoning.
"""

from collections.abc import Callable, Mapping
from typing import Any

from vtkmodules.vtkCommonDataModel import (
    vtkCellData,
    vtkDataSet,
    vtkDataSetAttributes,
    vtkImageData,
    vtkPointData,
    vtkPolyData,
    vtkRectilinearGrid,
    vtkStructuredGrid,
    vtkUnstructuredGrid,
)

from protomantis.components.vtk_components import (
    Property,
    find_properties,
)
from protomantis.graph.component import Component, InputPort, OutputPort
from protomantis.graph.ports import PortKind, PortType
from protomantis.vtk.arrays import (
    cells_to_arrays,
    data_array_to_array,
    get_named_array,
    points_to_array,
    set_named_array,
    validate_dataset,
)

CATEGORY = 'VTK data'
ICON = 'mdi-database-outline'

_DATASET_CLASSES = (
    vtkPolyData, vtkImageData, vtkUnstructuredGrid, vtkStructuredGrid, vtkRectilinearGrid,
)  # fmt: skip
# About how VTK keeps the object, not about the geometry.
_SKIPPED_PROPERTIES = {'Editable'}
_CELL_PROPERTIES = ('Verts', 'Lines', 'Polys', 'Strips')
_ARRAY_READERS: dict[str, Callable[[Any], Any]] = {
    'Points': points_to_array,
    **dict.fromkeys(_CELL_PROPERTIES, cells_to_arrays),
    **dict.fromkeys(('XCoordinates', 'YCoordinates', 'ZCoordinates'), data_array_to_array),
}


def build_vtk_data_components() -> list[Component]:
    """A component per class of dataset, and one each for the named arrays on points and cells."""
    components = [_build_dataset_component(vtk_class) for vtk_class in _DATASET_CLASSES]
    components += [
        _build_attributes_component(
            vtk_class=vtkPointData,
            get_attributes=lambda dataset: dataset.point_data,
            count_rows=lambda dataset: dataset.GetNumberOfPoints(),
            owner='point',
        ),
        _build_attributes_component(
            vtk_class=vtkCellData,
            get_attributes=lambda dataset: dataset.cell_data,
            count_rows=lambda dataset: dataset.GetNumberOfCells(),
            owner='cell',
        ),
    ]
    return components


def _build_dataset_component(vtk_class: type[vtkDataSet]) -> Component:
    properties = {
        name: item
        for name, item in find_properties(vtk_class).items()
        if name not in _SKIPPED_PROPERTIES
    }

    def run(arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        dataset = vtk_class()
        if 'input' in arguments:
            # Other nodes use the input too, so the changes go into a copy
            dataset.ShallowCopy(arguments['input'])
        for name, item in properties.items():
            if name in arguments:
                item.set_value(dataset, arguments[name])
        if isinstance(dataset, vtkPolyData):
            # The copy still has the index of the cells it had before
            dataset.DeleteCells()
            cell_arrays = [getattr(dataset, f'Get{name}')() for name in _CELL_PROPERTIES]
        elif isinstance(dataset, vtkUnstructuredGrid):
            cell_arrays = [dataset.GetCells()] if dataset.GetCells() is not None else []
        else:
            cell_arrays = []
        validate_dataset(dataset=dataset, cell_arrays=cell_arrays)
        return dataset, *(_read_property(dataset, name) for name in properties)

    class_name = vtk_class().GetClassName()
    return Component(
        id=f'vtk.{class_name}',
        name=class_name,
        category=CATEGORY,
        inputs=(
            InputPort(name='input', type=PortType(PortKind.GEOMETRY, object_class=vtk_class)),
            *(_build_input_port(item) for item in properties.values()),
        ),
        outputs=(
            OutputPort(name='output', type=PortType(PortKind.GEOMETRY, object_class=vtk_class)),
            *(OutputPort(name=name, type=item.port.type) for name, item in properties.items()),
        ),
        run=run,
        description=(
            f'The parts of a {class_name}, as arrays where they hold numbers. What is wired in'
            ' replaces that part in a copy; without an input it makes a new one.'
        ),
        icon=ICON,
    )


def _build_input_port(item: Property) -> InputPort:
    """The port of a property without a default: what is left open stays as the input has it."""
    return InputPort(name=item.port.name, type=item.port.type, description=item.port.description)


def _read_property(dataset: vtkDataSet, name: str) -> Any:
    value = getattr(dataset, f'Get{name}')()
    if value is None or name not in _ARRAY_READERS:
        return value
    return _ARRAY_READERS[name](value)


def _build_attributes_component(
    vtk_class: type[vtkDataSetAttributes],
    get_attributes: Callable[[Any], Any],
    count_rows: Callable[[Any], int],
    owner: str,
) -> Component:
    def run(arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        dataset = arguments['input'].NewInstance()
        dataset.ShallowCopy(arguments['input'])
        attributes = get_attributes(dataset)
        if 'values' in arguments:
            set_named_array(
                attributes=attributes,
                name=arguments['name'],
                values=arguments['values'],
                num_rows=count_rows(dataset),
            )
        return dataset, get_named_array(attributes, arguments['name'])

    geometry_type = PortType(PortKind.GEOMETRY, object_class=vtkDataSet)
    class_name = vtk_class().GetClassName()
    return Component(
        id=f'vtk.{class_name}',
        name=class_name,
        category=CATEGORY,
        inputs=(
            InputPort(name='input', type=geometry_type, is_required=True),
            InputPort(
                name='name',
                type=PortType(PortKind.TEXT),
                is_required=True,
                description='The name of the array, such as Normals.',
            ),
            InputPort(
                name='values',
                type=PortType(PortKind.ARRAY),
                description=f'A value or a row per {owner}, to set; leave open to read the array.',
            ),
        ),
        outputs=(
            OutputPort(name='output', type=geometry_type),
            OutputPort(name='values', type=PortType(PortKind.ARRAY)),
        ),
        run=run,
        description=f'Read or set a named array with a value, or a row of values, per {owner}.',
        icon=ICON,
    )
