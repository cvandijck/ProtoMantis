"""Components from NumPy's functions, found by looking through its namespace."""

import inspect
from collections.abc import Callable, Mapping
from functools import partial
from typing import Any

import numpy as np

from protomantis.graph.component import Component, InputPort, OutputPort
from protomantis.graph.ports import PortKind, PortType

CATEGORY = 'NumPy'
ICON = 'mdi-matrix'

_NAMESPACES = {'numpy': np, 'numpy.linalg': np.linalg}
# Parameters about memory, dtypes and dispatch, which mean nothing on a canvas.
_SKIPPED_PARAMETERS = {
    'casting', 'copy', 'device', 'dtype', 'initial', 'keepdims', 'like', 'mean', 'order', 'out',
    'signature', 'stream', 'subok', 'where',
}  # fmt: skip
# Files, text output, settings, and functions that take a function or a type.
_SKIPPED_FUNCTIONS = {
    'apply_along_axis', 'apply_over_axes', 'array2string', 'array_repr', 'array_str',
    'asarray_chkfinite', 'base_repr', 'binary_repr', 'busday_count', 'busday_offset', 'can_cast',
    'common_type', 'copyto', 'datetime_as_string', 'datetime_data', 'finfo',
    'format_float_positional', 'format_float_scientific', 'from_dlpack', 'frombuffer', 'fromfile',
    'fromfunction', 'fromiter',
    'frompyfunc', 'fromregex', 'fromstring', 'genfromtxt', 'get_include', 'get_printoptions',
    'getbufsize', 'geterr', 'geterrcall', 'info', 'is_busday', 'isdtype', 'issubdtype', 'iterable',
    'load', 'loadtxt', 'may_share_memory', 'min_scalar_type', 'mintypecode', 'nested_iters',
    'piecewise', 'printoptions', 'promote_types', 'put', 'put_along_axis', 'putmask', 'place',
    'require', 'result_type', 'save', 'savetxt', 'savez', 'savez_compressed', 'set_printoptions',
    'setbufsize', 'seterr', 'seterrcall', 'shares_memory', 'show_config', 'show_runtime', 'test',
    'typename', 'errstate', 'einsum_path', 'fill_diagonal',
}  # fmt: skip


def find_numpy_components() -> dict[str, Callable[[], Component]]:
    """A builder per NumPy function, by component id; building reads the signature."""
    builders = {}
    for namespace, module in _NAMESPACES.items():
        for name in sorted(module.__all__):
            function = getattr(module, name)
            is_function = callable(function) and not isinstance(function, type)
            if is_function and name not in _SKIPPED_FUNCTIONS and _has_signature(function):
                component_id = f'{namespace}.{name}'
                builders[component_id] = partial(_build_component, component_id, function)
    return builders


def _has_signature(function: Callable) -> bool:
    try:
        inspect.signature(function)
    except ValueError:
        return False
    return True


def _build_component(component_id: str, function: Callable) -> Component:
    array_type = PortType(PortKind.ARRAY)
    names_by_position = []
    inputs = []
    takes_sequence = False
    for parameter in inspect.signature(function).parameters.values():
        if parameter.kind is parameter.VAR_KEYWORD or parameter.name in _SKIPPED_PARAMETERS:
            continue
        if parameter.kind is parameter.VAR_POSITIONAL:
            # Such as np.meshgrid(*xi): one input that takes any number of wires
            takes_sequence = True
        elif parameter.kind is parameter.POSITIONAL_ONLY:
            names_by_position.append(parameter.name)

        default = parameter.default
        is_required = default is parameter.empty
        is_list = parameter.kind is parameter.VAR_POSITIONAL or parameter.name in ('arrays', 'tup')
        has_plain_default = isinstance(default, bool | int | float | str)
        if isinstance(default, bool):
            port_type = PortType(PortKind.BOOLEAN)
        elif isinstance(default, int):
            port_type = PortType(PortKind.INTEGER)
        elif isinstance(default, str):
            port_type = PortType(PortKind.TEXT)
        elif parameter.name == 'axis':
            port_type = PortType(PortKind.INTEGER)
        else:
            port_type = PortType(PortKind.ARRAY, is_list=is_list)
        inputs.append(
            InputPort(
                name=parameter.name,
                type=port_type,
                default=default if has_plain_default else None,
                is_required=is_required,
                is_shown=is_required or len(inputs) < 3,
            )
        )

    num_outputs = function.nout if isinstance(function, np.ufunc) else 1
    output_names = ['result'] if num_outputs == 1 else [f'out{i + 1}' for i in range(num_outputs)]

    def run(arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        kwargs = {
            name: value.item() if isinstance(value, np.ndarray) and value.ndim == 0 else value
            for name, value in arguments.items()
        }
        args = [kwargs.pop(name) for name in names_by_position if name in kwargs]
        if takes_sequence:
            sequence = next(port.name for port in inputs if port.type.is_list)
            args.extend(kwargs.pop(sequence, []))
        result = function(*args, **kwargs)
        return (result,) if num_outputs == 1 else tuple(result)

    # A function that gives several arrays gives a list, whose items nodes after it run over
    return Component(
        id=component_id,
        name=component_id.replace('numpy.', 'np.', 1),
        category=CATEGORY,
        inputs=tuple(inputs),
        outputs=tuple(OutputPort(name=name, type=array_type) for name in output_names),
        run=run,
        description=_get_summary(function),
        icon=ICON,
    )


def _get_summary(function: Callable) -> str:
    """The first paragraph of the docstring, after the signature line that a ufunc's has."""
    paragraphs = (inspect.getdoc(function) or '').split('\n\n')
    if paragraphs[0].startswith(f'{getattr(function, "__name__", "")}('):
        paragraphs = paragraphs[1:]
    return paragraphs[0].strip() if paragraphs else ''
