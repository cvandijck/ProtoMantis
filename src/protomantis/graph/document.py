"""The file format of a graph."""

import json
import math
from collections.abc import Callable
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict

from protomantis.graph.component import Component
from protomantis.graph.graph import Graph, GraphError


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

    Raises:
        GraphError: If a component or a port is unknown, or a wire is not valid.
    """
    graph = Graph()
    try:
        for record in document.nodes:
            node = graph.add_node(
                component=get_component(record.component), x=record.x, y=record.y, node_id=record.id
            )
            for input_name in record.values:
                node.component.get_input(input_name)
            node.values = dict(record.values)
            if record.shown_inputs is not None:
                node.shown_inputs = set(record.shown_inputs)
            node.is_previewed = record.is_previewed
        for wire in document.wires:
            graph.add_wire(**wire.model_dump())
    except KeyError as error:
        raise GraphError(f"Can't build the graph: {error.args[0]}") from error
    return graph
