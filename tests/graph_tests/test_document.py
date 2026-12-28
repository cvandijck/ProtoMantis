import pytest

from tests.utils import build_test_component

from protomantis.graph.document import GraphDocument, build_document, build_graph
from protomantis.graph.graph import Graph, GraphError


def scale(value: float = 1.0, factor: float = 2.0) -> float:
    return value * factor


def test_graph_survives_its_file():
    scale_component = build_test_component(scale)
    graph = Graph()
    first = graph.add_node(scale_component, x=5.0, y=7.0)
    first.values['value'] = 3.0
    first.is_previewed = False
    second = graph.add_node(scale_component)
    second.shown_inputs = {'value'}
    graph.add_wire(source=first.id, source_port='result', target=second.id, target_port='value')

    content = build_document(graph=graph, name='Scaled').model_dump_json(exclude_none=True)
    document = GraphDocument.model_validate_json(content)
    loaded = build_graph(document=document, get_component=lambda _: scale_component)

    assert document.name == 'Scaled'
    assert loaded.nodes == graph.nodes
    assert loaded.wires == graph.wires


def test_unknown_component_is_a_graph_error():
    document = GraphDocument.model_validate(
        {'nodes': [{'id': 'n1', 'component': 'user.gone', 'x': 0, 'y': 0}]}
    )
    with pytest.raises(GraphError, match='gone'):
        build_graph(document=document, get_component={}.__getitem__)
