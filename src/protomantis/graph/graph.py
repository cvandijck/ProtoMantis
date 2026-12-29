"""The graph a person builds: nodes, and the wires between their ports."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from protomantis.graph.component import Component
from protomantis.graph.ports import is_connectable


class GraphError(ValueError):
    """An edit that would make the graph invalid; the message is for the person who made it."""


@dataclass
class Node:
    """A component placed in a graph, with the values typed into its inputs."""

    id: str
    component: Component
    x: float = 0.0
    y: float = 0.0
    values: dict[str, Any] = field(default_factory=dict)
    shown_inputs: set[str] = field(default_factory=set)
    is_previewed: bool = True

    def get_value(self, input_name: str) -> Any:
        """The value typed into an input, or else its default."""
        return self.values.get(input_name, self.component.get_input(input_name).default)


@dataclass(frozen=True)
class Wire:
    """A connection from an output of one node to an input of another."""

    source: str
    source_port: str
    target: str
    target_port: str

    @property
    def id(self) -> str:
        return f'{self.source}.{self.source_port}->{self.target}.{self.target_port}'


class Graph:
    """Nodes by id and the wires between them, without cycles.

    An input takes one wire, and a new wire replaces it; one that takes a list takes any number.
    """

    def __init__(self) -> None:
        self._nodes: dict[str, Node] = {}
        self._wires: list[Wire] = []

    @property
    def nodes(self) -> list[Node]:
        return list(self._nodes.values())

    @property
    def wires(self) -> list[Wire]:
        return list(self._wires)

    def __contains__(self, node_id: object) -> bool:
        return node_id in self._nodes

    def __len__(self) -> int:
        return len(self._nodes)

    def get_node(self, node_id: str) -> Node:
        """The node with this id.

        Raises:
            KeyError: If the graph has no such node.
        """
        return self._nodes[node_id]

    def add_node(
        self,
        component: Component,
        x: float = 0.0,
        y: float = 0.0,
        node_id: str | None = None,
    ) -> Node:
        """Place a component in the graph.

        Raises:
            GraphError: If the graph already has a node with ``node_id``.
        """
        if node_id is None:
            number = 1
            while f'n{number}' in self._nodes:
                number += 1
            node_id = f'n{number}'
        if node_id in self._nodes:
            raise GraphError(f'The graph already has a node {node_id!r}')
        node = Node(
            id=node_id,
            component=component,
            x=x,
            y=y,
            shown_inputs={port.name for port in component.inputs if port.is_shown},
        )
        self._nodes[node_id] = node
        return node

    def remove_node(self, node_id: str) -> None:
        """Remove a node with its wires."""
        del self._nodes[node_id]
        self._wires = [wire for wire in self._wires if node_id not in (wire.source, wire.target)]

    def add_wire(self, source: str, source_port: str, target: str, target_port: str) -> Wire:
        """Connect an output to an input.

        Raises:
            GraphError: If the types don't match, or the wire would close a loop.
        """
        source_type = self._nodes[source].component.get_output(source_port).type
        target_type = self._nodes[target].component.get_input(target_port).type
        if not is_connectable(source=source_type, target=target_type):
            raise GraphError(f"Can't connect {source_type.label} to {target_type.label}")
        if source == target or source in self.list_downstream(target):
            raise GraphError("Can't connect: the wire would close a loop")

        wire = Wire(source=source, source_port=source_port, target=target, target_port=target_port)
        self._wires = [
            other
            for other in self._wires
            if other != wire
            and (target_type.is_list or (other.target, other.target_port) != (target, target_port))
        ]
        self._wires.append(wire)
        self._nodes[target].shown_inputs.add(target_port)
        return wire

    def move_wire(
        self, wire_id: str, source: str, source_port: str, target: str, target_port: str
    ) -> Wire:
        """Put a wire between other ports, in the same place among the wires of a list.

        Raises:
            GraphError: If the wire can't go there; it then stays where it was.
            KeyError: If the graph has no such wire.
        """
        wires_before = self._wires
        old_wire = next((wire for wire in wires_before if wire.id == wire_id), None)
        if old_wire is None:
            raise KeyError(wire_id)

        # Without the old wire, which would count for a loop
        self._wires = [wire for wire in wires_before if wire != old_wire]
        try:
            new_wire = self.add_wire(
                source=source, source_port=source_port, target=target, target_port=target_port
            )
        except GraphError:
            self._wires = wires_before
            raise

        kept_wires = set(self._wires) - {new_wire}
        self._wires = [
            new_wire if wire == old_wire else wire
            for wire in wires_before
            if wire == old_wire or wire in kept_wires
        ]
        return new_wire

    def remove_wire(self, wire_id: str) -> Wire | None:
        """Remove a wire and return it, or return ``None`` if the graph has no such wire."""
        for wire in self._wires:
            if wire.id == wire_id:
                self._wires.remove(wire)
                return wire
        return None

    def list_wires_to(self, node_id: str) -> list[Wire]:
        return [wire for wire in self._wires if wire.target == node_id]

    def list_wires_from(self, node_id: str) -> list[Wire]:
        return [wire for wire in self._wires if wire.source == node_id]

    def list_downstream(self, node_id: str) -> set[str]:
        """The ids of the nodes that depend on a node, directly or through others."""
        downstream: set[str] = set()
        pending = [node_id]
        while pending:
            for wire in self.list_wires_from(pending.pop()):
                if wire.target not in downstream:
                    downstream.add(wire.target)
                    pending.append(wire.target)
        return downstream

    def sort_nodes(self) -> Iterable[Node]:
        """The nodes, each after the nodes it depends on."""
        num_open_wires = {node_id: len(self.list_wires_to(node_id)) for node_id in self._nodes}
        ready = [node_id for node_id, count in num_open_wires.items() if count == 0]
        while ready:
            node_id = ready.pop(0)
            yield self._nodes[node_id]
            for wire in self.list_wires_from(node_id):
                num_open_wires[wire.target] -= 1
                if num_open_wires[wire.target] == 0:
                    ready.append(wire.target)
