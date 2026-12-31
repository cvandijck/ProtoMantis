from collections.abc import Callable
from functools import partial

import pytest

from tests.utils import build_test_component

from protomantis.graph.document import GraphDocument, build_document, build_graph
from protomantis.graph.graph import Graph, GraphError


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


def test_unknown_component_is_a_graph_error():
    document = GraphDocument.model_validate(
        {'nodes': [{'id': 'n1', 'component': 'user.gone', 'x': 0, 'y': 0}]}
    )
    with pytest.raises(GraphError, match='gone'):
        build_graph(document=document, get_component={}.__getitem__)
