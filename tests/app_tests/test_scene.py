from vtkmodules.vtkCommonCore import reference
from vtkmodules.vtkCommonDataModel import vtkPolyData
from vtkmodules.vtkFiltersSources import vtkPlaneSource
from vtkmodules.vtkRenderingCore import vtkActor, vtkMapper

from tests.utils import build_test_component

from protomantis.app.scene import GraphScene
from protomantis.graph.evaluation import NodeResult, NodeStatus
from protomantis.graph.graph import Node
from protomantis.vtk.engine import RenderEngine


def make_plane() -> vtkPolyData:
    plane = vtkPlaneSource()
    plane.Update()
    return plane.GetOutput()


def test_only_the_selected_node_moves_to_the_front():
    render_engine = RenderEngine()
    scene = GraphScene(render_engine)
    component = build_test_component(make_plane)
    results = {
        node_id: NodeResult(status=NodeStatus.OK, outputs={'result': make_plane()})
        for node_id in ('first', 'second')
    }
    scene.update(
        nodes=[Node(id=node_id, component=component) for node_id in results],
        get_result=results.__getitem__,
    )
    first, second = render_engine.renderer.GetActors()  # type: ignore

    for selected_id, front, back in (('first', first, second), ('second', second, first)):
        scene.update_appearance(
            selected_ids=[selected_id],
            color=(0.5, 0.5, 0.5),
            selected_color=(1.0, 0.0, 0.0),
            has_edges=False,
        )
        # The browser gets these from the mappers, and ignores them while the setting is off
        assert vtkMapper.GetResolveCoincidentTopology()
        assert front.GetProperty().GetColor() == (1.0, 0.0, 0.0)
        assert _get_face_offset(front) < _get_face_offset(back) == (0.0, 0.0)


def _get_face_offset(actor: vtkActor) -> tuple[float, float]:
    factor, units = reference(0.0), reference(0.0)
    mapper = actor.GetMapper()
    mapper.GetRelativeCoincidentTopologyPolygonOffsetParameters(factor, units)  # type: ignore
    return float(factor), float(units)  # type: ignore
