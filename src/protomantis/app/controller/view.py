"""The 3D view's controller: camera, colors, axes and the pushes to the browser."""

import asyncio
from typing import Any

from trame.widgets import vtklocal

from protomantis.app.config import AppConfig
from protomantis.app.scene import GraphScene
from protomantis.app.state import AppState
from protomantis.app.ui.themes import ACCENTS, convert_hex_to_rgb, get_theme
from protomantis.vtk.engine import RenderEngine

# The direction the camera looks in and which way is up, by view.
VIEW_DIRECTIONS = {
    'iso': ((-1, -1, -0.8), (0, 0, 1)),
    'x': ((-1, 0, 0), (0, 0, 1)),
    'y': ((0, -1, 0), (0, 0, 1)),
    'z': ((0, 0, -1), (0, 1, 0)),
}


class ViewController:
    """The 3D view. Others change the graph's scene and call ``update`` to show it."""

    def __init__(
        self, state: AppState, render_engine: RenderEngine, scene: GraphScene, config: AppConfig
    ) -> None:
        self._state = state
        self._render_engine = render_engine
        self._scene = scene
        self._view: vtklocal.LocalView | None = None

        state.layout.data.dark_theme = config.default_theme == 'dark'
        state.layout.data.accent = config.default_accent
        state.layout.bind_changes(
            {
                state.layout.name.dark_theme: self._on_appearance_change,
                state.layout.name.accent: self._on_appearance_change,
            }
        )
        state.graph.bind_changes({state.graph.name.selected_ids: self._on_appearance_change})
        state.viewport.bind_changes(
            {
                state.viewport.name.axes_visible: self._on_axes_visible_change,
                state.viewport.name.parallel_projection: self._on_projection_change,
                state.viewport.name.edges_visible: self._on_appearance_change,
            }
        )
        self.look_from('iso', push=False)

    def register_view(self, view: vtklocal.LocalView) -> None:
        self._view = view
        # The axes are a widget of the interactor, which the view does not follow by itself
        view.register_vtk_object(self._render_engine.axes_widget)

    def update(self) -> None:
        """Color the scene and send what changed, at most ``max_update_rate`` times a second."""
        layout = self._state.layout.data
        colors = get_theme(layout.dark_theme).colors
        self._render_engine.set_background(convert_hex_to_rgb(colors.viewport))
        self._scene.update_appearance(
            selected_ids=self._state.graph.data.selected_ids,
            color=convert_hex_to_rgb(colors.geometry),
            selected_color=convert_hex_to_rgb(ACCENTS[layout.accent].bright),
            has_edges=self._state.viewport.data.edges_visible,
        )
        self._render_engine.renderer.ResetCameraClippingRange()
        if self._view is None:
            return
        if _has_running_event_loop():
            self._view.update_throttle()
        else:
            self._view.update()

    def fit_view(self) -> None:
        self._render_engine.fit_camera()
        self._push_camera()

    def look_from(self, view_name: str, push: bool = True) -> None:
        """Turn to one of ``VIEW_DIRECTIONS`` and fit the scene in view."""
        direction, view_up = VIEW_DIRECTIONS[view_name]
        self._render_engine.look_along(direction=direction, view_up=view_up)
        if push:
            self._push_camera()

    def update_camera_from_browser(self, camera_states: list[dict[str, Any]]) -> None:
        """Copy the browser's camera, so that the next push does not undo a person's rotation.

        The axes have a camera of their own, which the browser sends too.
        """
        if self._view is None:
            return
        camera_id = self._view.get_wasm_id(self._render_engine.renderer.GetActiveCamera())
        for camera_state in camera_states:
            if camera_state.get('Id') == camera_id:
                self._render_engine.set_camera(
                    position=camera_state['Position'],
                    focal_point=camera_state['FocalPoint'],
                    view_up=camera_state['ViewUp'],
                    parallel_scale=camera_state.get('ParallelScale'),
                )

    def _push_camera(self) -> None:
        if self._view is not None:
            self._view.update(push_camera=True)

    def _on_appearance_change(self, _value: Any) -> None:
        self.update()

    def _on_axes_visible_change(self, axes_visible: bool) -> None:
        self._render_engine.set_axes_visibility(axes_visible)
        self.update()

    def _on_projection_change(self, parallel_projection: bool) -> None:
        self._render_engine.set_parallel_projection(parallel_projection)
        self._push_camera()


def _has_running_event_loop() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True
