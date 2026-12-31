"""The page: title bar, drawer, the graph beside the 3D view, and the footer."""

import trame.widgets.vuetify3 as v3
from trame.ui.vuetify3 import VAppLayout
from trame.widgets import client, html, vtklocal
from trame_server import Server

from protomantis import __version__
from protomantis.app.config import AppConfig
from protomantis.app.controller import AppController
from protomantis.app.state import AppState
from protomantis.app.ui.components.graph_canvas import GraphCanvas
from protomantis.app.ui.components.library_panel import LibraryPanel
from protomantis.app.ui.components.node_panel import NodePanel
from protomantis.app.ui.components.title_bar import TITLE, TitleBar
from protomantis.app.ui.components.viewport_toolbar import ViewportToolbar
from protomantis.app.ui.logo import build_logo
from protomantis.app.ui.scripts import build_restore_appearance_expression, build_script
from protomantis.app.ui.splash import build_closed_template
from protomantis.app.ui.style import build_svg_data_uri, read_stylesheet
from protomantis.app.ui.themes import ACCENTS, build_vuetify_themes

DRAWER_WIDTH = 300


class AppLayout(VAppLayout):
    def __init__(
        self, server: Server, config: AppConfig, state: AppState, controller: AppController
    ) -> None:
        super().__init__(
            server,
            vuetify_config={
                'theme': {
                    'defaultTheme': config.default_theme,
                    'themes': build_vuetify_themes(config.default_accent),
                }
            },
        )
        server.state.trame__title = TITLE
        server.state.trame__favicon = build_svg_data_uri(
            build_logo(ACCENTS[config.default_accent].bright)
        )
        server.state.trame__template_error = build_closed_template(
            dark_theme_key=str(state.layout.name.dark_theme),
            accent_key=str(state.layout.name.accent),
        )
        self._config = config
        self._app_state = state
        self._controller = controller

        with self:
            build_script(server=server, state=state, actions=controller.graph)
            client.ClientTriggers(
                mounted=build_restore_appearance_expression(
                    dark_theme_key=str(state.layout.name.dark_theme),
                    accent_key=str(state.layout.name.accent),
                )
                + ' utils.protomantis.restoreGraph();'
            )
            client.Style(read_stylesheet())
            TitleBar(state=state, actions=controller.graph)
            # Before the drawer, so that it spans the page as the title bar does
            with v3.VFooter(app=True, border=True, classes='app-footer'):
                v3.VSpacer()
                html.Span(
                    v_text=(f"Object.keys({state.graph.name.nodes}).length + ' nodes'",),
                )
                v3.VDivider(vertical=True, classes='hairline')
                html.Span(f'{TITLE} <span class="mono">v{__version__.split("+")[0]}</span>')
                v3.VProgressCircular(
                    indeterminate=('!!trame__busy',), color='primary', size=14, width=2
                )
            self._build_drawer()
            with v3.VMain(), html.Div(classes='workspace'):
                self._build_workspace()
            v3.VSnackbar(
                v_model=(state.graph.name.has_message,),
                text=(state.graph.name.message,),
                timeout=5000,
                location='bottom',
                color='surface',
            )

    def _build_drawer(self) -> None:
        state = self._app_state
        active_tab = state.layout.name.active_tab
        with v3.VNavigationDrawer(
            v_model=(state.layout.name.drawer,), width=DRAWER_WIDTH, classes='app-drawer'
        ):
            with v3.VTabs(
                v_model=(active_tab,),
                grow=True,
                density='comfortable',
                color='primary',
                classes='drawer-tabs',
            ):
                v3.VTab('Components', value='components')
                v3.VTab('Node', value='node')
            v3.VDivider(classes='hairline')
            with v3.VTabsWindow(v_model=(active_tab,), classes='drawer-window'):
                with v3.VTabsWindowItem(value='components'):
                    LibraryPanel(state=state.library)
                with v3.VTabsWindowItem(value='node'):
                    NodePanel(state=state.graph, actions=self._controller.graph)

    def _build_workspace(self) -> None:
        state = self._app_state
        graph_open = state.layout.name.graph_open
        with html.Div(classes='workspace__split'):
            canvas = GraphCanvas(
                state=state.graph,
                library_state=state.library,
                actions=self._controller.graph,
                v_show=(graph_open,),
            )
            html.Div(
                v_show=(graph_open,),
                classes='resize-handle',
                raw_attrs=[
                    # Not a keyword: trame leaves out the events it doesn't know
                    '@pointerdown="utils.protomantis.startResize($event)"',
                    'role="separator"',
                    'aria-label="Graph width"',
                ],
            )
            with html.Div(classes='viewport'):
                view = vtklocal.LocalView(
                    self._controller.render_engine.render_window,
                    # The server has no display to draw on: the browser draws the scene
                    render_on_init=False,
                    throttle_rate=self._config.max_update_rate,
                    end_interaction=(
                        self._controller.view.update_camera_from_browser,
                        '[$event]',
                    ),
                )
        ViewportToolbar(state=state, actions=self._controller.view, view_ref=view.ref_name)
        self._controller.view.register_view(view)
        self._controller.graph.register_canvas(canvas.sync)
