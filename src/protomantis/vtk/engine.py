"""The render window that the browser draws: its camera, axes and actors."""

from collections.abc import Sequence

import numpy as np
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401
from vtkmodules.vtkInteractionStyle import vtkInteractorStyleMultiTouchCamera
from vtkmodules.vtkInteractionWidgets import vtkOrientationMarkerWidget
from vtkmodules.vtkRenderingAnnotation import vtkAxesActor
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkLight,
    vtkMapper,
    vtkRenderer,
    vtkRenderWindow,
    vtkRenderWindowInteractor,
)

type Color = tuple[float, float, float]


class RenderEngine:
    """A renderer, window and interactor that the server fills and the browser draws.

    The server never calls ``Render()``: it needs no display or GPU, and without them that call
    crashes. The light is explicit, as VTK would only add its own at the first ``Render()``.
    """

    def __init__(self) -> None:
        # Holds for all of VTK; without it, mappers ignore their depth offsets
        vtkMapper.SetResolveCoincidentTopologyToPolygonOffset()

        self.renderer = vtkRenderer()
        self.renderer.AutomaticLightCreationOff()
        light = vtkLight()
        light.SetLightTypeToHeadlight()
        self.renderer.AddLight(light)

        self.render_window = vtkRenderWindow()
        self.render_window.SetMultiSamples(8)
        self.render_window.AddRenderer(self.renderer)
        self.interactor = vtkRenderWindowInteractor()
        self.interactor.SetInteractorStyle(vtkInteractorStyleMultiTouchCamera())
        self.interactor.SetRenderWindow(self.render_window)

        self.axes_widget = vtkOrientationMarkerWidget()
        self.axes_widget.SetOrientationMarker(vtkAxesActor())
        self.axes_widget.SetInteractor(self.interactor)
        self.axes_widget.SetViewport(0.0, 0.0, 0.2, 0.2)
        self.axes_widget.SetCurrentRenderer(self.renderer)
        self.axes_widget.SetEnabled(True)
        self.axes_widget.InteractiveOff()

    def set_background(self, color: Color) -> None:
        self.renderer.SetBackground(*color)

    def add_actor(self, actor: vtkActor) -> None:
        self.renderer.AddActor(actor)

    def remove_actor(self, actor: vtkActor) -> None:
        self.renderer.RemoveActor(actor)

    def set_axes_visibility(self, is_visible: bool) -> None:
        """Show or hide the orientation axes; the widget itself stays on in the browser."""
        self.axes_widget.GetOrientationMarker().SetVisibility(is_visible)

    def set_parallel_projection(self, is_parallel: bool) -> None:
        """Switch between parallel and perspective projection, keeping the size on screen."""
        camera = self.renderer.GetActiveCamera()
        if bool(camera.GetParallelProjection()) == is_parallel:
            return
        half_angle_tangent = np.tan(np.radians(camera.GetViewAngle()) / 2)
        if is_parallel:
            camera.SetParallelScale(camera.GetDistance() * half_angle_tangent)
        else:
            distance = camera.GetParallelScale() / half_angle_tangent
            direction = np.array(camera.GetDirectionOfProjection())
            camera.SetPosition(*(np.array(camera.GetFocalPoint()) - direction * distance))
        camera.SetParallelProjection(is_parallel)
        self.renderer.ResetCameraClippingRange()

    def fit_camera(self) -> None:
        """Fit the scene in view, keeping the camera's direction."""
        self.renderer.ResetCamera()

    def look_along(self, direction: Sequence[float], view_up: Sequence[float]) -> None:
        """Turn the camera to look along ``direction`` and fit the scene in view."""
        camera = self.renderer.GetActiveCamera()
        focal_point = np.array(camera.GetFocalPoint())
        camera.SetPosition(*(focal_point - np.asarray(direction, dtype=float)))
        camera.SetViewUp(*view_up)
        self.renderer.ResetCamera()

    def set_camera(
        self,
        position: Sequence[float],
        focal_point: Sequence[float],
        view_up: Sequence[float],
        parallel_scale: float | None = None,
    ) -> None:
        camera = self.renderer.GetActiveCamera()
        camera.SetPosition(*position)
        camera.SetFocalPoint(*focal_point)
        camera.SetViewUp(*view_up)
        if parallel_scale is not None:
            camera.SetParallelScale(parallel_scale)
        self.renderer.ResetCameraClippingRange()
