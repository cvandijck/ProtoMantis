from collections.abc import Callable
from functools import partial

import pytest

from tests.utils import build_test_component

from protomantis.graph.document import GraphDocument, build_document, build_graph
from protomantis.graph.evaluation import GraphEvaluator, NodeStatus
from protomantis.graph.graph import Graph


def scale(value: float = 1.0, factor: float = 2.0) -> float:
    return value * factor


# Saved as YAML; earlier versions saved JSON
@pytest.mark.parametrize(
    'write_document',
    [GraphDocument.to_yaml, partial(GraphDocument.model_dump_json, indent=2, exclude_none=True)],
    ids=['yaml', 'json'],
)
def test_graph_survives_its_file(write_document: Callable[[GraphDocument], str]):
    scale_component = build_test_component(scale)
    graph = Graph()
    first = graph.add_node(scale_component, x=5.0, y=7.0)
    # Texts that YAML could take for something else, and a number that JSON writes as 1e-07
    first.values = {'value': 1e-07, 'factor': ['0', 'yes', '1e-5', '2026-12-31', 'a: b', 'é\n']}
    first.is_previewed = False
    second = graph.add_node(scale_component)
    second.shown_inputs = {'value'}
    graph.add_wire(source=first.id, source_port='result', target=second.id, target_port='value')

    content = write_document(build_document(graph=graph, name='Scaled'))
    document = GraphDocument.from_yaml(content)
    loaded = build_graph(document=document, get_component=lambda _: scale_component)

    assert document.name == 'Scaled'
    assert loaded.nodes == graph.nodes
    assert loaded.wires == graph.wires


def test_graph_with_a_missing_component_is_saved_unchanged():
    scale_component = build_test_component(scale)
    content = """\
version: 1
name: Shared
nodes:
- {id: n1, component: test.scale, x: 0, y: 0}
- {id: n2, component: test.scale, x: 0, y: 0}
- id: n3
  component: user.gone
  x: 1
  y: 2
  values: {size: 3, label: a, center: [0, 0, 1], is_flat: true}
  is_previewed: false
- {id: n4, component: user.gone, x: 1, y: 2, values: {size: 3}, shown_inputs: [label]}
- {id: n5, component: user.gone, x: 1, y: 2, values: {size: 3}, shown_inputs: []}
- {id: n6, component: test.scale, x: 0, y: 0, values: {gone: 2}}
wires:
- {source: n1, source_port: result, target: n3, target_port: items}
- {source: n2, source_port: result, target: n3, target_port: items}
- {source: n3, source_port: result, target: n6, target_port: value}
- {source: n1, source_port: gone, target: n6, target_port: also_gone}
"""
    document = GraphDocument.from_yaml(content)
    graph = build_graph(
        document=document, get_component={'test.scale': scale_component}.__getitem__
    )
    assert build_document(graph=graph, name='Shared') == document


def test_missing_component_fails_and_the_rest_runs():
    document = GraphDocument.model_validate(
        {
            'nodes': [
                {'id': 'n1', 'component': 'test.scale', 'x': 0, 'y': 0},
                {'id': 'n2', 'component': 'user.gone', 'x': 0, 'y': 0},
            ],
            'wires': [
                {'source': 'n1', 'source_port': 'result', 'target': 'n2', 'target_port': 'a'}
            ],
        }
    )
    components = {'test.scale': build_test_component(scale)}
    evaluator = GraphEvaluator(build_graph(document=document, get_component=components.__getitem__))
    evaluator.evaluate()
    assert evaluator.get_result('n1').outputs == {'result': 2.0}
    assert evaluator.get_result('n2').status is NodeStatus.ERROR


def test_missing_input_fails_until_its_value_is_cleared():
    document = GraphDocument.model_validate(
        {'nodes': [{'id': 'n1', 'component': 'test.scale', 'x': 0, 'y': 0, 'values': {'gone': 1}}]}
    )
    component = build_test_component(scale)
    graph = build_graph(document=document, get_component=lambda _: component)
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    assert 'has no input gone' in evaluator.get_result('n1').message

    graph.get_node('n1').values.clear()
    evaluator.invalidate('n1')
    evaluator.evaluate()
    assert evaluator.get_result('n1').outputs == {'result': 2.0}
