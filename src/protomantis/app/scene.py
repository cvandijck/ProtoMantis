"""The nodes' geometry in the 3D view: an actor per node that has something to show."""

from collections.abc import Callable, Iterable

from vtkmodules.vtkCommonDataModel import vtkPolyData
from vtkmodules.vtkRenderingCore import vtkActor, vtkPolyDataMapper

from protomantis.graph.evaluation import NodeResult
from protomantis.graph.graph import Node
from protomantis.vtk.engine import Color, RenderEngine
from protomantis.vtk.preview import build_preview

POINT_SIZE = 7.0
LINE_WIDTH = 2.0
# How far a selected node moves to the front: a factor of the slope of the face, and a fixed part.
# More would show what lies behind other faces, less leaves patches where faces share a place. The
# slope of a face is unknown to the lines and points on it, so these have a larger fixed part.
SELECTED_FACE_OFFSET = (-2.0, -10.0)
SELECTED_LINE_OFFSET = (-2.0, -100.0)
SELECTED_POINT_OFFSET = -100.0


class GraphScene:
    """Keeps the actors in step with the results of the nodes."""

    def __init__(self, render_engine: RenderEngine) -> None:
        self._render_engine = render_engine
        self._actors: dict[str, vtkActor] = {}
        # The result each preview was built from, so an unchanged node costs nothing
        self._previews: dict[str, tuple[NodeResult, vtkPolyData | None]] = {}

    @property
    def is_empty(self) -> bool:
        return not any(actor.GetVisibility() for actor in self._actors.values())

    def has_preview(self, node_id: str) -> bool:
        return node_id in self._previews and self._previews[node_id][1] is not None

    def update(self, nodes: Iterable[Node], get_result: Callable[[str], NodeResult]) -> None:
        """Show the results of ``nodes``, and drop the actors of all others."""
        node_ids = set()
        for node in nodes:
            node_ids.add(node.id)
            result = get_result(node.id)
            if node.id not in self._previews or self._previews[node.id][0] is not result:
                previews = (build_preview(value) for value in result.outputs.values())
                # A node's first output that can be drawn stands for the node
                preview = next((item for item in previews if item is not None), None)
                self._previews[node.id] = (result, preview)
                self._set_preview(node_id=node.id, preview=preview)
            if node.id in self._actors:
                self._actors[node.id].SetVisibility(node.is_previewed)

        for node_id in self._previews.keys() - node_ids:
            del self._previews[node_id]
            self._set_preview(node_id=node_id, preview=None)

    def _set_preview(self, node_id: str, preview: vtkPolyData | None) -> None:
        if preview is None:
            actor = self._actors.pop(node_id, None)
            if actor is not None:
                self._render_engine.remove_actor(actor)
            return
        if node_id not in self._actors:
            actor = vtkActor()
            mapper = vtkPolyDataMapper()
            mapper.ScalarVisibilityOff()
            actor.SetMapper(mapper)
            actor.GetProperty().SetPointSize(POINT_SIZE)
            actor.GetProperty().SetLineWidth(LINE_WIDTH)
            self._render_engine.add_actor(actor)
            self._actors[node_id] = actor
        self._actors[node_id].GetMapper().SetInputData(preview)  # type: ignore

    def update_appearance(
        self, selected_ids: Iterable[str], color: Color, selected_color: Color, has_edges: bool
    ) -> None:
        """Color the nodes, the selected ones apart, and show or hide the edges of the faces.

        Where nodes share a place, such as a polygon and its extrusion, the selected one is on top.
        """
        for node_id, actor in self._actors.items():
            is_selected = node_id in selected_ids
            actor_property = actor.GetProperty()
            actor_property.SetColor(*(selected_color if is_selected else color))
            actor_property.SetEdgeVisibility(has_edges)
            actor_property.SetEdgeColor(*(0.45 * channel for channel in color))

            # Drawing it last is not enough: the depths of equal places differ by rounding
            mapper = actor.GetMapper()
            mapper.SetRelativeCoincidentTopologyPolygonOffsetParameters(
                *(SELECTED_FACE_OFFSET if is_selected else (0.0, 0.0))
            )
            mapper.SetRelativeCoincidentTopologyLineOffsetParameters(
                *(SELECTED_LINE_OFFSET if is_selected else (0.0, 0.0))
            )
            mapper.SetRelativeCoincidentTopologyPointOffsetParameter(
                SELECTED_POINT_OFFSET if is_selected else 0.0
            )
