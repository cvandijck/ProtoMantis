from typing import Any

import pytest

from protomantis.app.node_view import build_node_view
from protomantis.components.library import build_library
from protomantis.graph.evaluation import GraphEvaluator, NodeResult, NodeStatus
from protomantis.graph.graph import Graph


def test_only_a_value_other_than_the_default_counts_as_changed():
    graph = Graph()
    node = graph.add_node(build_library().get_component('vtk.vtkSphereSource'))
    node.values = {'Radius': 0.5, 'Center': [0.0, 0.0, 0.0], 'EndPhi': 90.0}
    view = build_node_view(
        node=node,
        graph=graph,
        result=NodeResult(status=NodeStatus.OK),
        input_values=node.values,
        has_preview=True,
    )
    assert [port.name for port in view.inputs if port.is_changed] == ['EndPhi']
    assert view.input_groups == ['More']


@pytest.mark.parametrize(
    ('source_id', 'source_values', 'value', 'maximum'),
    [
        ('inputs.integer_slider', {'value': 3}, 3.0, 3.0),
        # A panel without a wire gives nothing, which leaves the default range
        ('inputs.panel', {}, 8.0, 10.0),
    ],
)
def test_slider_shows_the_value_it_gives_within_a_wired_range(
    source_id: str, source_values: dict[str, Any], value: float, maximum: float
):
    library = build_library()
    graph = Graph()
    limit = graph.add_node(library.get_component(source_id))
    limit.values = source_values
    slider = graph.add_node(library.get_component('inputs.number_slider'))
    slider.values = {'value': 8.0}
    graph.add_wire(source=limit.id, source_port='result', target=slider.id, target_port='maximum')
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()

    view = build_node_view(
        node=slider,
        graph=graph,
        result=evaluator.get_result(slider.id),
        input_values=evaluator.collect_inputs(slider),
        has_preview=False,
    )

    value_view = next(port for port in view.inputs if port.name == 'value')
    assert (value_view.value, value_view.minimum, value_view.maximum) == (value, 0.0, maximum)


def test_only_angles_get_a_dial():
    graph = Graph()
    node = graph.add_node(build_library().get_component('vtk.vtkSphereSource'))
    view = build_node_view(
        node=node,
        graph=graph,
        result=NodeResult(status=NodeStatus.OK),
        input_values={},
        has_preview=True,
    )
    dials = [port.name for port in view.inputs if port.editor == 'dial']
    assert dials == ['StartTheta', 'EndTheta', 'StartPhi', 'EndPhi']
