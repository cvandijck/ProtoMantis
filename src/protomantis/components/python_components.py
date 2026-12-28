"""Components from Python functions and classes, read from their signatures and type hints."""

import inspect
import types
from collections.abc import Callable, Mapping
from dataclasses import dataclass, fields, is_dataclass
from typing import Annotated, Any, Literal, Union, get_args, get_origin, get_type_hints

import numpy as np
from vtkmodules.vtkCommonDataModel import vtkDataSet

from protomantis.graph.component import Component, InputPort, OutputPort
from protomantis.graph.ports import PortKind, PortType

_COMPONENT_ATTRIBUTE = '__protomantis_component__'
DEFAULT_CATEGORY = 'My components'


@dataclass(frozen=True)
class Limits:
    """The range of a number, as ``Annotated[float, Limits(0, 10)]``: it gets a slider."""

    minimum: float
    maximum: float
    step: float | None = None


@dataclass(frozen=True)
class ComponentInfo:
    """How a function or class marked with ``component`` shows in the library."""

    name: str | None = None
    category: str = DEFAULT_CATEGORY
    icon: str = 'mdi-language-python'
    widget: str = ''


def component[T: Callable | type](
    name: str | None = None,
    category: str = DEFAULT_CATEGORY,
    icon: str = 'mdi-language-python',
    widget: str = '',
) -> Callable[[T], T]:
    """Mark a function or class as a component; it stays usable as before.

    Its parameters become inputs and its return value an output, or an output per field of a
    ``NamedTuple``. A class gives a component that creates an instance, one that reads its
    properties, and one per public method.
    """
    info = ComponentInfo(name=name, category=category, icon=icon, widget=widget)

    def mark(target: T) -> T:
        setattr(target, _COMPONENT_ATTRIBUTE, info)
        return target

    return mark


def find_component_info(target: object) -> ComponentInfo | None:
    """How ``target`` was marked with ``component``, or ``None`` if it was not."""
    # Not getattr: a subclass of a marked class is not marked itself
    return vars(target).get(_COMPONENT_ATTRIBUTE) if hasattr(target, '__dict__') else None


def format_name(name: str) -> str:
    """A label from a Python name: ``copy_to_points`` reads "Copy to points"."""
    words = name.strip('_').replace('_', ' ')
    return words[:1].upper() + words[1:]


def build_port_type(annotation: Any, default: Any = None) -> PortType:
    """The port type of a type hint; without one, that of the ``default`` value."""
    if annotation is inspect.Parameter.empty or annotation is Any:
        return _infer_port_type(default)

    origin = get_origin(annotation)
    if origin is Annotated:
        hint, *extras = get_args(annotation)
        port_type = build_port_type(hint, default)
        for extra in extras:
            if isinstance(extra, Limits):
                return PortType(
                    kind=port_type.kind,
                    minimum=extra.minimum,
                    maximum=extra.maximum,
                    step=extra.step,
                )
        return port_type
    if origin in (Union, types.UnionType):
        hints = [hint for hint in get_args(annotation) if hint is not type(None)]
        # A number broadcasts, so "an array or a number" is an array
        if np.ndarray in hints:
            return PortType(PortKind.ARRAY)
        return build_port_type(hints[0], default) if len(hints) == 1 else PortType(PortKind.ANY)
    if origin is Literal:
        choices = tuple(str(choice) for choice in get_args(annotation))
        return PortType(PortKind.CHOICE, choices=choices)
    if origin is list:
        item_type = build_port_type(get_args(annotation)[0])
        return PortType(item_type.kind, object_class=item_type.object_class, is_list=True)
    if origin is tuple:
        is_vector = get_args(annotation) == (float, float, float)
        return PortType(PortKind.VECTOR if is_vector else PortKind.ANY)
    return _build_class_port_type(origin or annotation)


def _build_class_port_type(value_class: Any) -> PortType:
    plain_kinds = {
        bool: PortKind.BOOLEAN,
        int: PortKind.INTEGER,
        float: PortKind.NUMBER,
        str: PortKind.TEXT,
        np.ndarray: PortKind.ARRAY,
    }
    if value_class in plain_kinds:
        return PortType(plain_kinds[value_class])
    if not isinstance(value_class, type) or value_class is object:
        return PortType(PortKind.ANY)
    is_geometry = issubclass(value_class, vtkDataSet)
    return PortType(PortKind.GEOMETRY if is_geometry else PortKind.OBJECT, object_class=value_class)


def _infer_port_type(default: Any) -> PortType:
    for value_class in (bool, int, float, str):
        if isinstance(default, value_class):
            return _build_class_port_type(value_class)
    return PortType(PortKind.ANY)


def build_function_component(
    function: Callable,
    component_id: str,
    info: ComponentInfo,
    name: str | None = None,
    self_class: type | None = None,
) -> Component:
    """Build the component that calls ``function``.

    ``self_class`` types the first parameter of a method, which has no type hint.
    """
    signature = inspect.signature(function)
    # A class's own hints are those of its attributes, not of its constructor
    hint_source = function.__init__ if isinstance(function, type) else function
    hints = get_type_hints(hint_source, include_extras=True)

    inputs = []
    for index, parameter in enumerate(signature.parameters.values()):
        if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD):
            continue
        is_required = parameter.default is parameter.empty
        default = None if is_required else parameter.default
        annotation = hints.get(parameter.name, parameter.empty)
        if index == 0 and self_class is not None:
            annotation = self_class
        inputs.append(
            InputPort(
                name=parameter.name,
                type=build_port_type(annotation, default),
                default=default,
                is_required=is_required,
                # A slider's or toggle's node has its control in place of its inputs
                is_shown=info.widget not in ('slider', 'toggle'),
            )
        )

    result_class = function if isinstance(function, type) else hints.get('return', Any)
    field_hints = _find_named_tuple_hints(result_class)
    if field_hints is None:
        outputs = (OutputPort(name='result', type=build_port_type(result_class)),)
    else:
        outputs = tuple(
            OutputPort(name=field_name, type=build_port_type(hint))
            for field_name, hint in field_hints.items()
        )

    positional = {
        parameter.name
        for parameter in signature.parameters.values()
        if parameter.kind is parameter.POSITIONAL_ONLY
    }

    def run(arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        # Positional-only parameters, as many NumPy functions have, can't go by name
        args = [value for key, value in arguments.items() if key in positional]
        kwargs = {key: value for key, value in arguments.items() if key not in positional}
        result = function(*args, **kwargs)
        return (result,) if field_hints is None else tuple(result)

    return Component(
        id=component_id,
        name=name or info.name or format_name(getattr(function, '__name__', component_id)),
        category=info.category,
        inputs=tuple(inputs),
        outputs=outputs,
        run=run,
        description=inspect.getdoc(function) or '',
        icon=info.icon,
        widget=info.widget,
    )


def _find_named_tuple_hints(result_class: Any) -> dict[str, Any] | None:
    is_named_tuple = (
        isinstance(result_class, type)
        and issubclass(result_class, tuple)
        and hasattr(result_class, '_fields')
    )
    return get_type_hints(result_class, include_extras=True) if is_named_tuple else None


def build_class_components(
    target_class: type, component_id: str, info: ComponentInfo
) -> list[Component]:
    """Build the components of a class: its constructor, its properties and its methods."""
    class_name = info.name or target_class.__name__
    components = [
        build_function_component(
            function=target_class, component_id=component_id, info=info, name=class_name
        )
    ]

    # What can be read from an instance: dataclass fields and properties
    readable: dict[str, Any] = {}
    if is_dataclass(target_class):
        class_hints = get_type_hints(target_class, include_extras=True)
        readable = {item.name: class_hints[item.name] for item in fields(target_class)}
    for member_name, member in inspect.getmembers(target_class):
        if isinstance(member, property) and member.fget and not member_name.startswith('_'):
            readable[member_name] = get_type_hints(member.fget).get('return', Any)
    if readable:
        components.append(
            _build_reader_component(
                target_class=target_class,
                component_id=f'{component_id}.properties',
                name=f'{class_name} properties',
                info=info,
                readable=readable,
            )
        )

    for method_name, method in inspect.getmembers(target_class, inspect.isfunction):
        if not method_name.startswith('_') and not _is_static(target_class, method_name):
            components.append(
                build_function_component(
                    function=method,
                    component_id=f'{component_id}.{method_name}',
                    info=info,
                    name=f'{class_name}.{method_name}',
                    self_class=target_class,
                )
            )
    return components


def _is_static(target_class: type, method_name: str) -> bool:
    return isinstance(inspect.getattr_static(target_class, method_name), staticmethod)


def _build_reader_component(
    target_class: type,
    component_id: str,
    name: str,
    info: ComponentInfo,
    readable: dict[str, Any],
) -> Component:
    def run(arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        return tuple(getattr(arguments['instance'], attribute) for attribute in readable)

    return Component(
        id=component_id,
        name=name,
        category=info.category,
        inputs=(InputPort(name='instance', type=build_port_type(target_class), is_required=True),),
        outputs=tuple(
            OutputPort(name=attribute, type=build_port_type(hint))
            for attribute, hint in readable.items()
        ),
        run=run,
        description=f'Read the properties of a {target_class.__name__}.',
        icon=info.icon,
    )
