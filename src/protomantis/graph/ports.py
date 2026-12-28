"""What a port takes or gives: port types, converting values to them and matching lists."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import numpy as np


class PortKind(StrEnum):
    """The kinds of values that travel along wires."""

    NUMBER = 'number'
    INTEGER = 'integer'
    BOOLEAN = 'boolean'
    TEXT = 'text'
    CHOICE = 'choice'
    VECTOR = 'vector'
    # Numbers of any shape, such as a list of values or a row per point; taken whole.
    ARRAY = 'array'
    GEOMETRY = 'geometry'
    # An instance of any other class, such as an implicit function.
    OBJECT = 'object'
    ANY = 'any'


class PortValueError(ValueError):
    """A value that a port cannot take."""


_NUMERIC_KINDS = {
    PortKind.NUMBER,
    PortKind.INTEGER,
    PortKind.BOOLEAN,
    PortKind.VECTOR,
    PortKind.ARRAY,
}
_INSTANCE_KINDS = {PortKind.GEOMETRY, PortKind.OBJECT}


@dataclass(frozen=True)
class PortType:
    """A kind of value with its limits.

    ``minimum``, ``maximum`` and ``step`` shape the slider that edits a number. ``object_class`` is
    the class of a geometry or an object. A type with ``is_list`` takes all values at once.
    """

    kind: PortKind
    object_class: type | None = None
    choices: tuple[str, ...] = ()
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None
    is_list: bool = False

    @property
    def is_editable(self) -> bool:
        """Whether a person can type the value, rather than only wire it."""
        return not self.is_list and self.kind not in {*_INSTANCE_KINDS, PortKind.ANY}

    @property
    def label(self) -> str:
        name = self.kind.value.capitalize()
        if self.kind in _INSTANCE_KINDS and self.object_class is not None:
            name = self.object_class.__name__
        return f'List of {name}' if self.is_list else name


def is_connectable(source: PortType, target: PortType) -> bool:
    """Whether a wire may run from an output of type ``source`` to an input of type ``target``.

    Classes match both ways, as an output declared as a base class often gives the class that the
    input needs; the value itself is checked when the node runs.
    """
    if PortKind.ANY in (source.kind, target.kind):
        return True
    if source.kind in _INSTANCE_KINDS and target.kind in _INSTANCE_KINDS:
        if source.object_class is None or target.object_class is None:
            return True
        return issubclass(source.object_class, target.object_class) or issubclass(
            target.object_class, source.object_class
        )
    if source.kind in _NUMERIC_KINDS and target.kind in _NUMERIC_KINDS:
        return True
    text_kinds = {PortKind.TEXT, PortKind.CHOICE}
    return source.kind in text_kinds and target.kind in text_kinds


def convert_value(value: Any, port_type: PortType) -> Any:
    """Convert one ``value`` to what a port of ``port_type`` passes to its component.

    Raises:
        PortValueError: If the port cannot take the value.
    """
    if port_type.is_list:
        item_type = PortType(kind=port_type.kind, object_class=port_type.object_class)
        items = value if isinstance(value, list) else [value]
        return [convert_value(item, item_type) for item in items]
    try:
        return _CONVERTERS[port_type.kind](value, port_type)
    except PortValueError:
        raise
    except (TypeError, ValueError) as error:
        raise PortValueError(f'{describe_value(value)} is not a {port_type.label}') from error


def _convert_number(value: Any, _port_type: PortType) -> float:
    return float(np.asarray(value, dtype=float).item())


def _convert_integer(value: Any, _port_type: PortType) -> int:
    return round(np.asarray(value, dtype=float).item())


def _convert_boolean(value: Any, _port_type: PortType) -> bool:
    return bool(np.asarray(value).item())


def _convert_text(value: Any, _port_type: PortType) -> str:
    return str(value)


def _convert_choice(value: Any, port_type: PortType) -> str:
    if value not in port_type.choices:
        raise PortValueError(f'{value!r} is not one of {", ".join(port_type.choices)}')
    return value


def _convert_vector(value: Any, _port_type: PortType) -> tuple[float, float, float]:
    x, y, z = np.asarray(value, dtype=float).reshape(3).tolist()
    return x, y, z


def _convert_array(value: Any, _port_type: PortType) -> np.ndarray:
    if isinstance(value, str):
        return parse_array(value)
    if _is_list_of_array_lists(value):
        raise PortValueError('These are lists of arrays in a list: a node takes one level of lists')
    array = np.asarray(value)
    if array.dtype.kind not in 'biufc':
        raise PortValueError(f'{describe_value(value)} does not hold numbers')
    return array


def _convert_instance(value: Any, port_type: PortType) -> Any:
    if port_type.object_class is not None and not isinstance(value, port_type.object_class):
        raise PortValueError(f'{describe_value(value)} is not a {port_type.object_class.__name__}')
    return value


def _keep_value(value: Any, _port_type: PortType) -> Any:
    return value


_CONVERTERS: dict[PortKind, Callable[[Any, PortType], Any]] = {
    PortKind.NUMBER: _convert_number,
    PortKind.INTEGER: _convert_integer,
    PortKind.BOOLEAN: _convert_boolean,
    PortKind.TEXT: _convert_text,
    PortKind.CHOICE: _convert_choice,
    PortKind.VECTOR: _convert_vector,
    PortKind.ARRAY: _convert_array,
    PortKind.GEOMETRY: _convert_instance,
    PortKind.OBJECT: _convert_instance,
    PortKind.ANY: _keep_value,
}


def parse_array(text: str) -> np.ndarray:
    """Read numbers separated by commas or spaces, with a semicolon between rows.

    One number gives an array without dimensions, so it broadcasts as a number does. Whole
    numbers stay whole, as NumPy needs them for shapes and indices.

    Raises:
        PortValueError: If the text holds something else, or rows of different lengths.
    """
    try:
        rows = [
            [_parse_number(number) for number in row.replace(',', ' ').split()]
            for row in text.split(';')
            if row.strip()
        ]
        array = np.array(rows[0] if len(rows) == 1 else rows)
    except ValueError as error:
        raise PortValueError(
            f"Can't read {text!r}: type numbers such as 1, 2, 3, with ; between rows"
        ) from error
    return array.reshape(()) if array.size == 1 else array


def _parse_number(text: str) -> float:
    try:
        return int(text)
    except ValueError:
        return float(text)


def split_items(value: Any, port_type: PortType) -> Sequence[Any] | None:
    """The items of a list given to a port that takes one item, or ``None`` for a single item.

    A component runs once per item: ten radii on a sphere give ten spheres. For a port that takes
    a list of arrays, such as the polygons of a mesh, an item is such a list.
    """
    if port_type.is_list and _is_list_of_array_lists(value):
        return value
    if port_type.is_list or port_type.kind is PortKind.ANY:
        return None
    if port_type.kind is PortKind.ARRAY:
        # A list of numbers is one array; a list of arrays is a list of items
        has_arrays = isinstance(value, list) and any(
            isinstance(item, np.ndarray) and item.ndim > 0 for item in value
        )
        return value if has_arrays else None
    item_dimensions = 1 if port_type.kind is PortKind.VECTOR else 0
    if isinstance(value, np.ndarray):
        return list(value) if value.ndim > item_dimensions else None
    if isinstance(value, list):
        is_one_vector = item_dimensions == 1 and all(np.ndim(item) == 0 for item in value)
        return None if is_one_vector else value
    return None


def _is_list_of_array_lists(value: Any) -> bool:
    return (
        isinstance(value, list)
        and all(isinstance(item, list) for item in value)
        and any(isinstance(array, np.ndarray) for item in value for array in item)
    )


def describe_value(value: Any) -> str:
    """A few words on a value, for a node's outputs and for messages."""
    if value is None:
        return 'Nothing'
    if isinstance(value, bool | np.bool_):
        return 'True' if value else 'False'
    if isinstance(value, int | np.integer):
        return str(value)
    if isinstance(value, float | np.floating):
        return f'{value:.4g}'
    if isinstance(value, str):
        return value if len(value) <= 40 else f'{value[:39]}…'
    if isinstance(value, tuple) and all(isinstance(item, int | float) for item in value):
        return f'({", ".join(f"{item:.4g}" for item in value)})'
    if isinstance(value, np.ndarray):
        if value.ndim == 0:
            return describe_value(value.item())
        return f'{" × ".join(str(size) for size in value.shape)} {value.dtype}'
    if isinstance(value, list):
        if not value:
            return 'Empty list'
        return f'{len(value)} × {type(value[0]).__name__}'
    return type(value).__name__
