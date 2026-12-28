"""The app's logic, without its widgets."""

from dataclasses import asdict

from protomantis.app.config import AppConfig
from protomantis.app.controller.graph import GraphController
from protomantis.app.controller.view import ViewController
from protomantis.app.scene import GraphScene
from protomantis.app.state import AppState
from protomantis.components.library import ComponentLibrary
from protomantis.vtk.engine import RenderEngine


class AppController:
    """Makes the controllers of the graph and of the 3D view, which share one scene."""

    def __init__(self, state: AppState, library: ComponentLibrary, config: AppConfig) -> None:
        self.render_engine = RenderEngine()
        scene = GraphScene(self.render_engine)
        self.view = ViewController(
            state=state, render_engine=self.render_engine, scene=scene, config=config
        )
        self.graph = GraphController(state=state, library=library, scene=scene, view=self.view)
        state.library.data.entries = [asdict(entry) for entry in library.entries]
