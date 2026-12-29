"""What the browser shows of a node: its ports, their values and how the last run went."""

from typing import Any

import numpy as np
from pydantic import BaseModel

from protomantis.graph.component import Component, InputPort
from protomantis.graph.evaluation import NodeResult, NodeStatus
from protomantis.graph.graph import Graph, Node
from protomantis.graph.ports import PortKind, describe_value

# The most rows of an array, or items of a list, that a panel node shows.
_MAX_PANEL_ROWS = 12


class InputView(BaseModel):
    """An input on a node and in the Node tab.

    ``editor`` names the control that edits the value: ``slider``, ``number``, ``switch``,
    ``select``, ``vector`` or ``text``; it is empty for an input that needs a wire.
    """

    name: str
    label: str
    kind: PortKind
    type_label: str
    description: str
    editor: str
    value: Any
    minimum: float | None
    maximum: float | None
    step: float | None
    choices: list[str]
    is_shown: bool
    is_changed: bool
    group: str
    # Where the value comes from: "Sphere · result" per wire
    sources: list[str]


class OutputView(BaseModel):
    name: str
    label: str
    kind: PortKind
    type_label: str
    summary: str


class NodeView(BaseModel):
    id: str
    name: str
    category: str
    component_id: str
    icon: str
    description: str
    widget: str
    inputs: list[InputView]
    # The headings over the inputs, after the main ones
    input_groups: list[str]
    outputs: list[OutputView]
    status: NodeStatus
    message: str
    milliseconds: float
    is_previewed: bool
    has_preview: bool
    # The lines of a panel node
    text: list[str]


def build_node_view(node: Node, graph: Graph, result: NodeResult, has_preview: bool) -> NodeView:
    component = node.component
    wires = graph.list_wires_to(node.id)
    inputs = []
    for port in component.inputs:
        sources = []
        for wire in wires:
            if wire.target_port == port.name:
                source = graph.get_node(wire.source).component
                sources.append(f'{source.name} · {format_port_name(wire.source_port)}')
        inputs.append(_build_input_view(node=node, port=port, sources=sources))
    return NodeView(
        id=node.id,
        name=component.name,
        category=component.category,
        component_id=component.id,
        icon=component.icon,
        description=component.description,
        widget=component.widget,
        inputs=inputs,
        input_groups=list(dict.fromkeys(port.group for port in component.inputs if port.group)),
        outputs=_build_output_views(component=component, result=result),
        status=result.status,
        message=result.message,
        milliseconds=round(result.seconds * 1000, 1),
        is_previewed=node.is_previewed,
        has_preview=has_preview,
        text=_format_lines(result.outputs.get('result')) if component.widget == 'panel' else [],
    )


def _build_input_view(node: Node, port: InputPort, sources: list[str]) -> InputView:
    value = node.get_value(port.name)
    editor = _choose_editor(port)
    if editor == 'text' and isinstance(value, list | tuple | np.ndarray):
        value = ', '.join(f'{number:g}' for number in np.ravel(value))
    elif editor == 'vector' and value is not None:
        # A coordinate is empty until someone fills in all three
        value = [number if number == '' else float(number) for number in value]
    minimum, maximum, step = port.type.minimum, port.type.maximum, port.type.step
    if node.component.widget == 'slider' and port.name == 'value':
        # This component's own inputs set the range of its slider
        minimum, maximum, step = (node.get_value(name) for name in ('minimum', 'maximum', 'step'))
        editor = 'slider'
    if step is None and port.type.kind is PortKind.INTEGER:
        step = 1
    elif step is None and minimum is not None and maximum is not None:
        step = (maximum - minimum) / 1000
    return InputView(
        name=port.name,
        label=format_port_name(port.name),
        kind=port.type.kind,
        type_label=port.type.label,
        description=port.description,
        editor=editor,
        value=value if editor else None,
        minimum=minimum,
        maximum=maximum,
        step=step,
        choices=list(port.type.choices),
        is_shown=port.name in node.shown_inputs,
        is_changed=_is_changed(node=node, port=port),
        group=port.group,
        sources=sources,
    )


def _is_changed(node: Node, port: InputPort) -> bool:
    return port.name in node.values and not np.array_equal(node.values[port.name], port.default)


def _choose_editor(port: InputPort) -> str:
    if not port.type.is_editable:
        return ''
    if port.type.kind in (PortKind.NUMBER, PortKind.INTEGER):
        has_range = port.type.minimum is not None and port.type.maximum is not None
        return 'slider' if has_range else 'number'
    return {
        PortKind.BOOLEAN: 'switch',
        PortKind.CHOICE: 'select',
        PortKind.VECTOR: 'vector',
    }.get(port.type.kind, 'text')


def format_port_name(name: str) -> str:
    """A label from a port's name; VTK's names, such as ``ClipFunction``, stay as they are."""
    return name.replace('_', ' ')


def _build_output_views(component: Component, result: NodeResult) -> list[OutputView]:
    views = []
    for port in component.outputs:
        has_value = port.name in result.outputs
        views.append(
            OutputView(
                name=port.name,
                label=format_port_name(port.name),
                kind=port.type.kind,
                type_label=port.type.label,
                summary=_summarize_output(result.outputs[port.name]) if has_value else '–',
            )
        )
    return views


def _summarize_output(value: Any) -> str:
    """A few words on an output, with the size of a geometry."""
    if hasattr(value, 'GetNumberOfPoints') and hasattr(value, 'GetNumberOfCells'):
        num_points, num_cells = value.GetNumberOfPoints(), value.GetNumberOfCells()
        return f'{num_points:,} points, {num_cells:,} cells'
    return describe_value(value)


def _format_lines(value: Any) -> list[str]:
    """The lines a panel shows of a value: an item or a row each, and how many are left out."""
    if isinstance(value, np.ndarray) and value.ndim > 0:
        rows = [
            ', '.join(describe_value(number) for number in np.ravel(row)[:6])
            for row in value[:_MAX_PANEL_ROWS]
        ]
    elif isinstance(value, list):
        rows = [_summarize_output(item) for item in value[:_MAX_PANEL_ROWS]]
    else:
        return [] if value is None else [_summarize_output(value)]
    num_left_out = len(value) - len(rows)
    return [*rows, f'… {num_left_out} more'] if num_left_out else rows
