"""The app: its library, state, controllers and page, on a trame server."""

from pathlib import Path

from trame.app import get_server
from trame_server import Server

from protomantis.app.config import AppConfig
from protomantis.app.controller import AppController
from protomantis.app.state import AppState
from protomantis.app.ui.layout import AppLayout
from protomantis.app.ui.splash import add_splash_route
from protomantis.components.library import ComponentLibrary, build_library

# The graph that a new session starts with.
START_EXAMPLE = 'Twisted tower'


class App:
    def __init__(
        self,
        config: AppConfig | None = None,
        library: ComponentLibrary | None = None,
        graph_path: Path | None = None,
        server: Server | None = None,
    ) -> None:
        """Build the app, open on the graph of ``graph_path`` or else on an example."""
        self.config = config or AppConfig()
        self.library = library or build_library(self.config.component_paths)
        self.server: Server = server or get_server(client_type='vue3')  # type: ignore
        self.state = AppState(self.server)
        self.controller = AppController(state=self.state, library=self.library, config=self.config)
        self.layout = AppLayout(
            server=self.server, config=self.config, state=self.state, controller=self.controller
        )
        add_splash_route(server=self.server, config=self.config)
        if graph_path is None:
            self.controller.graph.open_example(START_EXAMPLE)
        else:
            self.controller.graph.open_document(
                content=graph_path.read_text(encoding='utf-8'), path=graph_path
            )
        self.controller.graph.start_session(is_restorable=graph_path is None)

    def start(self, host: str, port: int, open_browser: bool) -> None:
        """Serve the app until it is stopped."""
        self.server.start(host=host, port=port, open_browser=open_browser)
