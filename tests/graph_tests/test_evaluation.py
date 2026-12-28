import pytest

from tests.utils import build_test_component

from protomantis.graph.evaluation import GraphEvaluator, NodeStatus
from protomantis.graph.graph import Graph


def list_numbers(count: int = 3) -> list[float]:
    return [float(index) for index in range(count)]


def add(first: float, second: float = 10.0) -> float:
    return first + second


def fail(value: float) -> float:
    raise RuntimeError('out of range')


@pytest.fixture
def graph() -> Graph:
    """``list_numbers`` (n1) into the first input of ``add`` (n2)."""
    graph = Graph()
    graph.add_node(build_test_component(list_numbers))
    graph.add_node(build_test_component(add))
    graph.add_wire(source='n1', source_port='result', target='n2', target_port='first')
    return graph


def test_list_into_a_single_input_runs_the_node_per_item(graph: Graph):
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    assert evaluator.get_result('n2').outputs['result'] == [10.0, 11.0, 12.0]


def test_shorter_list_repeats_its_last_item(graph: Graph):
    short = graph.add_node(build_test_component(list_numbers))
    short.values['count'] = 2
    graph.add_wire(source=short.id, source_port='result', target='n2', target_port='second')
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    assert evaluator.get_result('n2').outputs['result'] == [0.0, 2.0, 3.0]


def test_only_what_depends_on_an_edit_runs_again(graph: Graph):
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    numbers, total = evaluator.get_result('n1'), evaluator.get_result('n2')
    graph.get_node('n2').values['second'] = 0.0
    evaluator.invalidate('n2')
    evaluator.evaluate()
    assert evaluator.get_result('n1') is numbers
    assert evaluator.get_result('n2') is not total
    assert evaluator.get_result('n2').outputs['result'] == [0.0, 1.0, 2.0]


def test_error_stays_with_its_node_and_the_next_one_waits(graph: Graph):
    broken = graph.add_node(build_test_component(fail))
    after = graph.add_node(build_test_component(add))
    graph.add_wire(source='n1', source_port='result', target=broken.id, target_port='value')
    graph.add_wire(source=broken.id, source_port='result', target=after.id, target_port='first')
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    assert evaluator.get_result(broken.id).status is NodeStatus.ERROR
    assert evaluator.get_result(broken.id).message == 'out of range'
    assert evaluator.get_result(after.id).status is NodeStatus.WAITING
    assert evaluator.get_result('n2').status is NodeStatus.OK
