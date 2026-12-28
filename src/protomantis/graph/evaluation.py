"""Running a graph: each node once its inputs are known, and only again when they change."""

import logging
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from protomantis.graph.graph import Graph, Node
from protomantis.graph.ports import convert_value, split_items

LOGGER = logging.getLogger(__name__)

# The most times one node runs for the items of a list, so a wrong wire can't freeze the app.
MAX_ITEMS = 2000


class NodeStatus(StrEnum):
    OK = 'ok'
    # A required input has no value yet, or an earlier node gave none.
    WAITING = 'waiting'
    ERROR = 'error'


@dataclass(frozen=True, eq=False)
class NodeResult:
    """What came out of a node; ``outputs`` is empty unless the status is ``OK``."""

    status: NodeStatus
    outputs: dict[str, Any] = field(default_factory=dict)
    message: str = ''
    seconds: float = 0.0


class GraphEvaluator:
    """Runs a graph and keeps the result of each node until it is invalidated."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._results: dict[str, NodeResult] = {}

    def get_result(self, node_id: str) -> NodeResult:
        """The last result of a node.

        Raises:
            KeyError: If the node has not run since it was added or invalidated.
        """
        return self._results[node_id]

    def invalidate(self, node_id: str) -> None:
        """Drop the results of a node and of all that depends on it."""
        for stale_id in (node_id, *self._graph.list_downstream(node_id)):
            self._results.pop(stale_id, None)

    def evaluate(self) -> None:
        """Run the nodes without a result, each after the nodes it depends on."""
        self._results = {
            node_id: result for node_id, result in self._results.items() if node_id in self._graph
        }
        for node in self._graph.sort_nodes():
            if node.id not in self._results:
                self._results[node.id] = self._run_node(node)

    def _run_node(self, node: Node) -> NodeResult:
        """Run one node. An error in a component is a result: the rest of the graph still runs."""
        start = time.perf_counter()
        try:
            inputs = self._collect_inputs(node)
            missing = [
                port.name
                for port in node.component.inputs
                if port.is_required and port.name not in inputs
            ]
            if missing:
                return NodeResult(
                    status=NodeStatus.WAITING, message=f'Waiting for {", ".join(missing)}'
                )
            outputs = _run_per_item(node=node, inputs=inputs)
        except Exception as error:  # noqa: BLE001: a component can raise anything
            LOGGER.info('%s (%s) failed: %s', node.component.name, node.id, error)
            return NodeResult(
                status=NodeStatus.ERROR,
                message=str(error) or type(error).__name__,
                seconds=time.perf_counter() - start,
            )
        return NodeResult(
            status=NodeStatus.OK, outputs=outputs, seconds=time.perf_counter() - start
        )

    def _collect_inputs(self, node: Node) -> dict[str, Any]:
        """The values of a node's inputs: from their wires, else as typed, else the default."""
        wires = self._graph.list_wires_to(node.id)
        inputs: dict[str, Any] = {}
        for port in node.component.inputs:
            port_wires = [wire for wire in wires if wire.target_port == port.name]
            if not port_wires:
                value = node.get_value(port.name)
                if value is not None:
                    inputs[port.name] = value
                continue
            values = []
            for wire in port_wires:
                value = self._results[wire.source].outputs.get(wire.source_port)
                if value is None:
                    continue
                if port.type.is_list and isinstance(value, list):
                    values.extend(value)
                else:
                    values.append(value)
            if values:
                inputs[port.name] = values if port.type.is_list else values[0]
        return inputs


def _run_per_item(node: Node, inputs: dict[str, Any]) -> dict[str, Any]:
    """Run a node's component, once per item where an input that takes one item gets a list.

    Lists of different lengths run as long as the longest: a shorter one repeats its last item.
    """
    component = node.component
    lists = {}
    for name, value in inputs.items():
        items = split_items(value=value, port_type=component.get_input(name).type)
        if items is not None:
            lists[name] = items

    # One run, or one per item of the longest list
    num_items = max((len(items) for items in lists.values()), default=1)
    if num_items > MAX_ITEMS:
        raise ValueError(f'{num_items} items: a node runs for at most {MAX_ITEMS}')
    if any(len(items) == 0 for items in lists.values()):
        return {port.name: [] for port in component.outputs}

    runs = []
    for index in range(num_items):
        arguments = {}
        for name, value in inputs.items():
            if name in lists:
                value = lists[name][min(index, len(lists[name]) - 1)]
            arguments[name] = convert_value(value, component.get_input(name).type)
        runs.append(component.run(arguments))

    if not lists:
        return {port.name: value for port, value in zip(component.outputs, runs[0], strict=True)}
    return {
        port.name: [values[index] for values in runs]
        for index, port in enumerate(component.outputs)
    }
