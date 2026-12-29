import pytest

from tests.utils import build_test_component

from protomantis.graph.graph import Graph, GraphError


def negate(value: float = 1.0) -> float:
    return -value


def add_all(values: list[float]) -> float:
    return sum(values)


def test_wire_that_closes_a_loop_is_refused():
    graph = Graph()
    first, second = (graph.add_node(build_test_component(negate)) for _ in range(2))
    graph.add_wire(source=first.id, source_port='result', target=second.id, target_port='value')
    with pytest.raises(GraphError, match='loop'):
        graph.add_wire(source=second.id, source_port='result', target=first.id, target_port='value')


def test_new_wire_replaces_the_old_one_except_on_a_list_input():
    graph = Graph()
    sources = [graph.add_node(build_test_component(negate)) for _ in range(2)]
    single = graph.add_node(build_test_component(negate))
    many = graph.add_node(build_test_component(add_all))
    for source in sources:
        graph.add_wire(
            source=source.id, source_port='result', target=single.id, target_port='value'
        )
        graph.add_wire(source=source.id, source_port='result', target=many.id, target_port='values')
    assert [wire.source for wire in graph.list_wires_to(single.id)] == [sources[1].id]
    assert len(graph.list_wires_to(many.id)) == 2


def test_moved_wire_keeps_its_place_in_a_list():
    graph = Graph()
    sources = [graph.add_node(build_test_component(negate)) for _ in range(3)]
    many = graph.add_node(build_test_component(add_all))
    wires = [
        graph.add_wire(source=source.id, source_port='result', target=many.id, target_port='values')
        for source in sources[:2]
    ]
    graph.move_wire(
        wire_id=wires[0].id,
        source=sources[2].id,
        source_port='result',
        target=many.id,
        target_port='values',
    )
    assert [wire.source for wire in graph.list_wires_to(many.id)] == [sources[2].id, sources[1].id]


def test_wire_moved_onto_another_of_a_list_becomes_one():
    graph = Graph()
    sources = [graph.add_node(build_test_component(negate)) for _ in range(2)]
    many = graph.add_node(build_test_component(add_all))
    wires = [
        graph.add_wire(source=source.id, source_port='result', target=many.id, target_port='values')
        for source in sources
    ]
    graph.move_wire(
        wire_id=wires[0].id,
        source=sources[1].id,
        source_port='result',
        target=many.id,
        target_port='values',
    )
    assert graph.wires == [wires[1]]


def test_wire_stays_when_its_move_is_refused():
    graph = Graph()
    first, second, third = (graph.add_node(build_test_component(negate)) for _ in range(3))
    for source, target in ((first, second), (second, third)):
        graph.add_wire(
            source=source.id, source_port='result', target=target.id, target_port='value'
        )
    before = graph.wires
    with pytest.raises(GraphError, match='loop'):
        graph.move_wire(
            wire_id=before[0].id,
            source=third.id,
            source_port='result',
            target=second.id,
            target_port='value',
        )
    assert graph.wires == before
