"""Components from VTK's classes, found by asking each class for its ports and properties.

VTK's sources and filters follow one pattern: data goes in and out through numbered ports, and
each setting has a ``SetName`` and a ``GetName``. So a class says itself what its component takes
and gives, and none has to be written by hand. ADR 0004 has the reasoning.
"""

import importlib
import re
import warnings
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import partial
from typing import Any

import numpy as np
from vtkmodules import vtkCommonCore, vtkCommonDataModel
from vtkmodules.vtkCommonComputationalGeometry import vtkParametricFunction
from vtkmodules.vtkCommonDataModel import vtkDataObject, vtkDataSet, vtkImplicitFunction
from vtkmodules.vtkCommonExecutionModel import vtkAlgorithm, vtkThreadedImageAlgorithm
from vtkmodules.vtkCommonTransforms import vtkAbstractTransform

from protomantis.graph.component import Component, InputPort, OutputPort
from protomantis.graph.ports import PortKind, PortType
from protomantis.vtk.arrays import (
    cells_from_arrays,
    data_array_from_array,
    matrix_from_array,
    points_from_array,
)
from protomantis.vtk.errors import catch_vtk_errors

SOURCE_CATEGORY = 'VTK sources'
FILTER_CATEGORY = 'VTK filters'
FUNCTION_CATEGORY = 'VTK functions'

# Modules whose classes work on data alone: no windows, no writers.
_MODULE_NAMES = (
    'vtkCommonComputationalGeometry', 'vtkCommonDataModel', 'vtkCommonTransforms',
    'vtkFiltersCore', 'vtkFiltersExtraction', 'vtkFiltersGeneral', 'vtkFiltersGeometry',
    'vtkFiltersHybrid', 'vtkFiltersModeling', 'vtkFiltersPoints', 'vtkFiltersSources',
    'vtkFiltersTexture', 'vtkImagingCore', 'vtkImagingGeneral', 'vtkImagingHybrid',
    'vtkImagingMath', 'vtkImagingMorphological', 'vtkImagingSources', 'vtkIOGeometry', 'vtkIOPLY',
)  # fmt: skip
# Classes that are values for a filter's property rather than steps of a pipeline.
_FUNCTION_CLASSES = (vtkImplicitFunction, vtkParametricFunction, vtkAbstractTransform)

# Base classes with settings that all their subclasses share, such as the number of threads.
_SHARED_CLASSES = (*_FUNCTION_CLASSES, vtkThreadedImageAlgorithm)

# A class with more settings than fit keeps the first few as its main ones.
_MAX_UNGROUPED_SETTINGS = 7
_NUM_MAIN_SETTINGS = 4
_MORE_GROUP = 'More'
# Beyond this, VTK's limits only say that there is none.
_MAX_SLIDER_LIMIT = 1e6

_SETTER_SIGNATURE = re.compile(r'^Set\w+\(self,\s*(?P<parameters>.*?)\)\s*->', re.DOTALL)
_METHOD_SIGNATURE = re.compile(r'^\w+\(self,\s*(?P<parameters>.*?)\)\s*->\s*None', re.DOTALL)
_TEXT_PROPERTY = re.compile(r'(Name|Text|String|Prefix|Pattern)$')


# The classes that only hold numbers: a property that takes one takes an array in a graph.
_ARRAY_BUILDERS: dict[str, Callable[[Any], Any]] = {
    'vtkPoints': points_from_array,
    'vtkCellArray': cells_from_arrays,
    'vtkDataArray': data_array_from_array,
    'vtkMatrix4x4': matrix_from_array,
}


@dataclass(frozen=True)
class Property:
    """A setting of a class: its input port, and how to pass a value to the class."""

    port: InputPort
    set_value: Callable[[Any, Any], None]


def find_vtk_components() -> dict[str, tuple[str, Callable[[], Component]]]:
    """The category and a builder of the component of each VTK class, by component id.

    Building asks for every property, so it waits until someone uses the class.
    """
    found = {}
    # Some classes report an error as soon as they are made or asked for their ports
    is_display_on = vtkCommonCore.vtkObject.GetGlobalWarningDisplay()
    vtkCommonCore.vtkObject.GlobalWarningDisplayOff()
    for module_name in _MODULE_NAMES:
        module = importlib.import_module(f'vtkmodules.{module_name}')
        for class_name, vtk_class in vars(module).items():
            if not isinstance(vtk_class, type) or vtk_class.__module__ != module.__name__:
                continue
            category = _find_category(vtk_class)
            if category is not None:
                component_id = f'vtk.{class_name}'
                found[component_id] = (
                    category,
                    partial(_build_component, component_id, vtk_class, category),
                )
    vtkCommonCore.vtkObject.SetGlobalWarningDisplay(is_display_on)
    return found


def _find_category(vtk_class: type) -> str | None:
    """The category of a class that can be a component, or ``None`` for any other class."""
    is_function = issubclass(vtk_class, _FUNCTION_CLASSES)
    if not is_function and not issubclass(vtk_class, vtkAlgorithm):
        return None
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always', DeprecationWarning)
        try:
            instance = vtk_class()
        except TypeError:  # an abstract class
            return None
    # A deprecated class warns when it is made: leave those out, as they will go
    if caught:
        return None
    if is_function:
        return FUNCTION_CATEGORY
    if not isinstance(instance, vtkAlgorithm) or instance.GetNumberOfOutputPorts() == 0:
        return None
    output_classes = [_get_output_class(instance, 0)]
    input_classes = [
        _get_input_class(instance, index) for index in range(instance.GetNumberOfInputPorts())
    ]
    # Tables, graphs and block structures have nothing to show in the 3D view
    data_classes = (vtkDataSet, vtkDataObject)
    if not all(
        issubclass(data_class, vtkDataSet) or data_class in data_classes
        for data_class in (*output_classes, *input_classes)
    ):
        return None
    return FILTER_CATEGORY if input_classes else SOURCE_CATEGORY


def _get_output_class(algorithm: vtkAlgorithm, index: int) -> type:
    name = algorithm.GetOutputPortInformation(index).Get(vtkDataObject.DATA_TYPE_NAME())
    return getattr(vtkCommonDataModel, name or '', vtkDataObject)


def _get_input_class(algorithm: vtkAlgorithm, index: int) -> type:
    information = algorithm.GetInputPortInformation(index)
    name = information.Get(vtkAlgorithm.INPUT_REQUIRED_DATA_TYPE())
    return getattr(vtkCommonDataModel, name or '', vtkDataObject)


def _build_component(component_id: str, vtk_class: type, category: str) -> Component:
    properties = find_properties(vtk_class)
    is_algorithm = issubclass(vtk_class, vtkAlgorithm)
    data_ports = _build_data_ports(vtk_class) if is_algorithm else []
    if is_algorithm:
        algorithm = vtk_class()
        output_classes = [
            _get_output_class(algorithm, index)
            for index in range(algorithm.GetNumberOfOutputPorts())
        ]
        outputs = tuple(
            OutputPort(
                name='output' if index == 0 else f'output_{index}',
                type=PortType(PortKind.GEOMETRY, object_class=output_class),
            )
            for index, output_class in enumerate(output_classes)
        )
    else:
        outputs = (
            OutputPort(name='function', type=PortType(PortKind.OBJECT, object_class=vtk_class)),
        )

    def run(arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        instance = vtk_class()
        # In the order of the properties, as the methods come after the settings
        for name, item in properties.items():
            # A setter can have side effects: leave a property at its default alone
            if name in arguments and not _is_same(arguments[name], item.port.default):
                item.set_value(instance, arguments[name])
        if not is_algorithm:
            return (instance,)
        with catch_vtk_errors(instance):
            _connect_data(algorithm=instance, data_ports=data_ports, arguments=arguments)
            instance.Update()
        return tuple(_copy_output(instance, index) for index in range(len(outputs)))

    return Component(
        id=component_id,
        name=component_id.removeprefix('vtk.'),
        category=category,
        inputs=(*data_ports, *(item.port for item in properties.values())),
        outputs=outputs,
        run=run,
        description=_get_class_description(vtk_class),
        icon='mdi-cube-outline' if is_algorithm else 'mdi-function',
    )


def _is_same(value: Any, default: Any) -> bool:
    return default is not None and bool(np.array_equal(value, default))


def _build_data_ports(vtk_class: type) -> list[InputPort]:
    algorithm = vtk_class()
    num_ports = algorithm.GetNumberOfInputPorts()
    ports = []
    for index in range(num_ports):
        information = algorithm.GetInputPortInformation(index)
        ports.append(
            InputPort(
                name='input' if index == 0 else f'input_{index}',
                type=PortType(
                    PortKind.GEOMETRY,
                    object_class=_get_input_class(algorithm, index),
                    is_list=bool(information.Get(vtkAlgorithm.INPUT_IS_REPEATABLE())),
                ),
                is_required=not information.Get(vtkAlgorithm.INPUT_IS_OPTIONAL()),
            )
        )
    return ports


def _connect_data(
    algorithm: vtkAlgorithm, data_ports: list[InputPort], arguments: Mapping[str, Any]
) -> None:
    for index, port in enumerate(data_ports):
        if port.name not in arguments:
            continue
        data = arguments[port.name]
        for item in data if port.type.is_list else [data]:
            algorithm.AddInputDataObject(index, item)


def _copy_output(algorithm: vtkAlgorithm, index: int) -> vtkDataObject:
    """An output as data of its own, which does not keep the algorithm alive or change with it."""
    output = algorithm.GetOutputDataObject(index)
    copy = output.NewInstance()
    copy.ShallowCopy(output)
    return copy


def _get_class_description(vtk_class: type) -> str:
    """The class's documentation without its first lines, which repeat the name and superclass."""
    paragraphs = (vtk_class.__doc__ or '').strip().split('\n\n')
    summary = paragraphs[0].partition(' - ')[2].strip()
    details = [text for text in paragraphs[1:] if not text.startswith('Superclass:')]
    return '\n\n'.join([summary[:1].upper() + summary[1:], *details[:2]]).strip()


def find_properties(vtk_class: type) -> dict[str, Property]:
    """The settings that a class adds to VTK's base classes, by name."""
    base_class = vtkAlgorithm if issubclass(vtk_class, vtkAlgorithm) else vtkCommonCore.vtkObject
    instance = vtk_class()
    # In the order of VTK's headers: the main settings first, and related ones together
    methods = dict.fromkeys(name for owner in vtk_class.__mro__ for name in vars(owner))
    names = [
        name.removeprefix('Set')
        for name in methods
        if name.startswith('Set')
        and hasattr(vtk_class, f'Get{name.removeprefix("Set")}')
        and not hasattr(base_class, name)
    ]
    properties = {}
    for name in names:
        # "SetScaleModeToScaleByScalar" is a choice of "SetScaleMode"
        is_choice = any(other != name and name.startswith(f'{other}To') for other in names)
        if is_choice or name.startswith(('Input', 'Output', 'SourceConnection', 'SourceData')):
            continue
        port = _build_property_port(vtk_class=vtk_class, instance=instance, name=name)
        if port is not None:
            properties[port.name] = Property(
                port=port, set_value=_build_setter(instance=instance, name=name, port=port)
            )
    properties = _group_properties(vtk_class=vtk_class, properties=properties)
    if base_class is not vtkAlgorithm:
        properties |= _find_number_methods(vtk_class)
    if hasattr(vtk_class, 'SetNumberOfContours') and hasattr(vtk_class, 'SetValue'):
        port = InputPort(
            name='ContourValues',
            type=PortType(PortKind.ARRAY),
            default=[0.0],
            description='The values to contour or cut at.',
        )
        properties.pop('NumberOfContours', None)
        properties = {port.name: Property(port=port, set_value=_set_contour_values), **properties}
    return properties


def _group_properties(vtk_class: type, properties: dict[str, Property]) -> dict[str, Property]:
    """Put the properties that are rarely used in groups, which a new node does not show.

    Those are what a class shares with all of its kind, and what comes late in a long header. An
    input that needs a wire stays, as it is often what the class is for.
    """
    shared = {
        name: owner.__name__
        for owner in _SHARED_CLASSES
        if issubclass(vtk_class, owner)
        for name in properties
        if hasattr(owner, f'Set{name}')
    }
    settings = [
        name
        for name, item in properties.items()
        if name not in shared and item.port.type.is_editable and item.port.default is not None
    ]
    num_main = len(settings) if len(settings) <= _MAX_UNGROUPED_SETTINGS else _NUM_MAIN_SETTINGS
    groups = {name: f'From {owner}' for name, owner in shared.items()}
    groups |= dict.fromkeys(settings[num_main:], _MORE_GROUP)
    return {
        name: replace(item, port=replace(item.port, group=groups[name], is_shown=False))
        if name in groups
        else item
        for name, item in properties.items()
    }


def _find_number_methods(vtk_class: type) -> dict[str, Property]:
    """The methods that change an instance by numbers alone, such as ``RotateZ`` of a transform.

    They keep the order of VTK's headers. For a transform that is moving, turning and scaling, which
    VTK applies to geometry the other way round: it is scaled in place, turned and then moved.
    """
    names = [
        name
        for owner in vtk_class.__mro__
        if issubclass(owner, _FUNCTION_CLASSES)
        for name in vars(owner)
        if not name.startswith(('Set', 'Get', '_'))
    ]
    instance = vtk_class()
    methods = {}
    for name in dict.fromkeys(names):
        documentation = getattr(vtk_class, name).__doc__ or ''
        parameter_types = _parse_parameter_types(_METHOD_SIGNATURE.match(documentation))
        if not parameter_types or set(parameter_types) != {'float'}:
            continue

        # What changes nothing: the scale that a new transform has, or else no distance or angle
        num_parameters = len(parameter_types)
        get_neutral = getattr(instance, f'Get{name}', None)
        neutral = [0.0] * num_parameters if get_neutral is None else list(get_neutral())
        kind = {1: PortKind.NUMBER, 3: PortKind.VECTOR}.get(num_parameters, PortKind.ARRAY)
        port = InputPort(
            name=name,
            type=PortType(kind),
            default=neutral[0] if kind is PortKind.NUMBER else neutral,
            description=_get_description(documentation),
        )
        methods[name] = Property(port=port, set_value=partial(_call_with_numbers, name))
    return methods


def _call_with_numbers(method_name: str, instance: Any, value: Any) -> None:
    getattr(instance, method_name)(*np.ravel(value).tolist())


def _build_setter(instance: Any, name: str, port: InputPort) -> Callable[[Any, Any], None]:
    """How to pass a value of a property's port to an instance of the class."""
    build_from_array = _ARRAY_BUILDERS.get(_find_parameter_types(type(instance), name)[0])
    if build_from_array is not None:
        return lambda target, value: getattr(target, f'Set{name}')(build_from_array(value))
    if port.type.kind is PortKind.CHOICE:
        choices = _find_choices(instance=instance, name=name)
        return lambda target, value: getattr(target, choices[value])()
    if port.type.kind in (PortKind.VECTOR, PortKind.ARRAY):
        # Such as the dimensions of an image: VTK takes no floats for them
        is_whole = all(isinstance(item, int) for item in getattr(instance, f'Get{name}')())
        item_type = int if is_whole else float
        return lambda target, value: getattr(target, f'Set{name}')(
            [item_type(item) for item in np.ravel(value)]
        )
    return lambda target, value: getattr(target, f'Set{name}')(value)


def _set_contour_values(instance: Any, value: np.ndarray) -> None:
    contour_values = np.asarray(value, dtype=float).reshape(-1).tolist()
    instance.SetNumberOfContours(len(contour_values))
    for index, contour_value in enumerate(contour_values):
        instance.SetValue(index, contour_value)


def _find_choices(instance: Any, name: str) -> dict[str, str]:
    """The setters of a property with named choices, by choice."""
    prefix = f'Set{name}To'
    return {
        setter.removeprefix(prefix): setter
        for setter in dir(instance)
        if setter.startswith(prefix) and not setter.endswith(('MinValue', 'MaxValue'))
    }


def _build_property_port(vtk_class: type, instance: Any, name: str) -> InputPort | None:
    """The input port of a property, or ``None`` if a graph can't give its value."""
    parameter_types = _find_parameter_types(vtk_class, name)
    if not parameter_types:
        return None
    description = _get_description(getattr(vtk_class, f'Set{name}').__doc__ or '')

    if len(parameter_types) == 1 and parameter_types[0] in _ARRAY_BUILDERS:
        # Cells of different sizes don't fit in one array
        port_type = PortType(PortKind.ARRAY, is_list=parameter_types[0] == 'vtkCellArray')
        return InputPort(name=name, type=port_type, description=description)

    # An instance of another class, such as the plane of a clip filter
    object_class = _find_function_class(parameter_types[0]) if len(parameter_types) == 1 else None
    if object_class is not None:
        port_type = PortType(PortKind.OBJECT, object_class=object_class)
        return InputPort(name=name, type=port_type, description=description)

    try:
        default = getattr(instance, f'Get{name}')()
    except TypeError:  # an indexed property, such as GetValue(index)
        return None
    choices = _find_choices(instance=instance, name=name)
    if len(choices) > 1:
        port_type = PortType(PortKind.CHOICE, choices=tuple(choices))
        default = _find_choice(instance=instance, name=name, value=default, choices=choices)
    elif parameter_types == ['str'] and _TEXT_PROPERTY.search(name):
        port_type = PortType(PortKind.TEXT)
    elif isinstance(default, bool) or hasattr(vtk_class, f'{name}On'):
        port_type = PortType(PortKind.BOOLEAN)
        default = bool(default)
    elif isinstance(default, int | float):
        port_type = _build_number_type(instance=instance, name=name, default=default)
    elif isinstance(default, tuple) and all(isinstance(item, int | float) for item in default):
        port_type = PortType(PortKind.VECTOR if len(default) == 3 else PortKind.ARRAY)
        default = [float(item) for item in default]
    else:
        return None
    return InputPort(name=name, type=port_type, default=default, description=description)


def _find_parameter_types(vtk_class: type, name: str) -> list[str]:
    """The types that a property's setter takes, as its documentation names them."""
    documentation = getattr(vtk_class, f'Set{name}').__doc__ or ''
    return _parse_parameter_types(_SETTER_SIGNATURE.match(documentation))


def _parse_parameter_types(match: re.Match[str] | None) -> list[str]:
    if match is None:
        return []
    return [
        parameter.rpartition(':')[2].strip()
        for parameter in re.split(r',\s*(?=\w+:)', match['parameters'])
    ]


def _get_description(documentation: str) -> str:
    """What the documentation of a method says after its signatures, on one line."""
    return ' '.join(documentation.partition('\n\n')[2].split())


def _find_function_class(type_name: str) -> type | None:
    for module_name in _MODULE_NAMES[:3]:
        module = importlib.import_module(f'vtkmodules.{module_name}')
        found = getattr(module, type_name, None)
        if isinstance(found, type) and issubclass(found, _FUNCTION_CLASSES):
            return found
    return None


def _find_choice(instance: Any, name: str, value: Any, choices: dict[str, str]) -> str | None:
    """The choice that a property's value stands for."""
    for choice, setter in choices.items():
        getattr(instance, setter)()
        if getattr(instance, f'Get{name}')() == value:
            return choice
    return None


def _build_number_type(instance: Any, name: str, default: float) -> PortType:
    limits = {}
    for limit, suffix in (('minimum', 'MinValue'), ('maximum', 'MaxValue')):
        get_limit = getattr(instance, f'Get{name}{suffix}', None)
        value = get_limit() if get_limit is not None else None
        limits[limit] = value if value is not None and abs(value) < _MAX_SLIDER_LIMIT else None
    kind = PortKind.INTEGER if isinstance(default, int) else PortKind.NUMBER
    return PortType(kind, minimum=limits['minimum'], maximum=limits['maximum'])
