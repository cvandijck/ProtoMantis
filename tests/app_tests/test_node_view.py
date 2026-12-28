from protomantis.app.node_view import build_node_view
from protomantis.components.library import build_library
from protomantis.graph.evaluation import NodeResult, NodeStatus
from protomantis.graph.graph import Graph


def test_only_a_value_other_than_the_default_counts_as_changed():
    graph = Graph()
    node = graph.add_node(build_library().get_component('vtk.vtkSphereSource'))
    node.values = {'Radius': 0.5, 'Center': [0.0, 0.0, 0.0], 'EndPhi': 90.0}
    view = build_node_view(
        node=node, graph=graph, result=NodeResult(status=NodeStatus.OK), has_preview=True
    )
    assert [port.name for port in view.inputs if port.is_changed] == ['EndPhi']
    assert view.input_groups == ['More']
