"""The file format of a graph."""

import json
import math
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Literal, NoReturn

import yaml
from pydantic import BaseModel, ConfigDict

from protomantis.graph.component import Component, InputPort, OutputPort
from protomantis.graph.graph import Graph, GraphError
from protomantis.graph.ports import PortKind, PortType


class NodeRecord(BaseModel):
    model_config = ConfigDict(extra='forbid')

    id: str
    component: str
    x: float
    y: float
    values: dict[str, Any] = {}
    # Left out when the node shows the inputs that its component shows from the start.
    shown_inputs: list[str] | None = None
    is_previewed: bool = True


class WireRecord(BaseModel):
    model_config = ConfigDict(extra='forbid')

    source: str
    source_port: str
    target: str
    target_port: str


class GraphDocument(BaseModel):
    """A graph as saved: the components by id, and only the values that a person typed."""

    model_config = ConfigDict(extra='forbid')

    version: Literal[1] = 1
    name: str = 'Untitled'
    nodes: list[NodeRecord] = []
    wires: list[WireRecord] = []

    @classmethod
    def from_yaml(cls, content: str) -> 'GraphDocument':
        """Read the text of a graph file, also one in JSON, as version 0.2.0 and earlier saved it.

        Raises:
            YAMLError: If the text is not YAML.
            ValidationError: If it holds something else than a graph.
        """
        try:
            # PyYAML by itself takes JSON's 1e-05 for a text
            records = json.loads(content)
        except json.JSONDecodeError:
            records = yaml.safe_load(content)
        return cls.model_validate(records)

    def to_yaml(self) -> str:
        """The text of the graph's file, with a line for each wire and for a node's values."""
        return yaml.safe_dump(
            self.model_dump(mode='json', exclude_none=True),
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=None,
            width=math.inf,
        )


def build_document(graph: Graph, name: str) -> GraphDocument:
    nodes = []
    for node in graph.nodes:
        default_inputs = {port.name for port in node.component.inputs if port.is_shown}
        is_default = node.shown_inputs == default_inputs
        nodes.append(
            NodeRecord(
                id=node.id,
                component=node.component.id,
                x=node.x,
                y=node.y,
                values=dict(node.values),
                shown_inputs=None if is_default else sorted(node.shown_inputs),
                is_previewed=node.is_previewed,
            )
        )
    wires = [
        WireRecord(
            source=wire.source,
            source_port=wire.source_port,
            target=wire.target,
            target_port=wire.target_port,
        )
        for wire in graph.wires
    ]
    return GraphDocument(name=name, nodes=nodes, wires=wires)


def build_graph(document: GraphDocument, get_component: Callable[[str], Component]) -> Graph:
    """Build the graph of a document, looking up its components with ``get_component``.

    A component or a port that is missing gets a stand-in that can't run, so that the rest of the
    graph opens and the file can be saved again without a loss.

    Raises:
        GraphError: If a wire is not valid, or two nodes have the same id.
    """
    graph = Graph()
    try:
        for record in document.nodes:
            try:
                component = get_component(record.component)
            except KeyError as error:
                component = _build_placeholder(
                    component_id=record.component, message=str(error.args[0])
                )
            node = graph.add_node(
                component=_add_missing_ports(
                    component=component, record=record, wires=document.wires
                ),
                x=record.x,
                y=record.y,
                node_id=record.id,
            )
            node.values = dict(record.values)
            if record.shown_inputs is not None:
                node.shown_inputs = set(record.shown_inputs)
            node.is_previewed = record.is_previewed
        for wire in document.wires:
            graph.add_wire(**wire.model_dump())
    except KeyError as error:
        raise GraphError(f"Can't build the graph: {error.args[0]}") from error
    return graph


def _build_placeholder(component_id: str, message: str) -> Component:
    """Stand in for a component that is missing: it has no ports of its own, and can't run."""

    def run(_arguments: Mapping[str, Any]) -> NoReturn:
        raise LookupError(message)

    return Component(
        id=component_id,
        name=component_id.rpartition('.')[2],
        category='Missing',
        inputs=(),
        outputs=(),
        run=run,
        icon='mdi-puzzle-remove',
        missing_names=(component_id,),
    )


def _add_missing_ports(
    component: Component, record: NodeRecord, wires: list[WireRecord]
) -> Component:
    """Give a component the ports that its node uses in the file and that it lacks.

    The node then keeps its values and wires. It fails for as long as such an input has a value,
    as a result without that value would be another one than its author made.
    """
    num_wires = Counter(wire.target_port for wire in wires if wire.target == record.id)
    used_inputs = dict.fromkeys([*record.values, *num_wires, *(record.shown_inputs or [])])
    known_inputs = {port.name for port in component.inputs}
    inputs = tuple(
        InputPort(
            name=name,
            type=_guess_port_type(value=record.values.get(name), num_wires=num_wires[name]),
            # So that the inputs that the node shows are saved as they were in the file
            is_shown=not record.shown_inputs,
        )
        for name in used_inputs
        if name not in known_inputs
    )
    used_outputs = dict.fromkeys(wire.source_port for wire in wires if wire.source == record.id)
    known_outputs = {port.name for port in component.outputs}
    outputs = tuple(
        OutputPort(name=name, type=PortType(kind=PortKind.ANY))
        for name in used_outputs
        if name not in known_outputs
    )
    if not inputs and not outputs:
        return component

    def run(arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        unknown_names = [port.name for port in inputs if port.name in arguments]
        # A placeholder tells that the whole component is missing
        if unknown_names and not component.missing_names:
            raise LookupError(f'{component.name} has no input {", ".join(unknown_names)}')
        return (*component.run(arguments), *(None for _ in outputs))

    missing_names = component.missing_names or tuple(
        f'{component.name} · {port.name}' for port in (*inputs, *outputs)
    )
    return replace(
        component,
        inputs=(*component.inputs, *inputs),
        outputs=(*component.outputs, *outputs),
        run=run,
        missing_names=missing_names,
    )


def _guess_port_type(value: Any, num_wires: int) -> PortType:
    """The type of a missing input, so that its value can be read and cleared."""
    kind = PortKind.ANY
    if num_wires == 0:
        if isinstance(value, bool):
            kind = PortKind.BOOLEAN
        elif isinstance(value, int | float):
            kind = PortKind.NUMBER
        elif isinstance(value, str):
            kind = PortKind.TEXT
        elif (
            isinstance(value, list)
            and len(value) == 3
            and all(isinstance(number, int | float) for number in value)
        ):
            kind = PortKind.VECTOR
    # Only a list keeps more than one wire
    return PortType(kind=kind, is_list=num_wires > 1)
