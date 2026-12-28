"""The tools of the 3D view, in a column beside it."""

import trame.widgets.vuetify3 as v3
from trame.widgets import html

from protomantis.app.state import AppState
from protomantis.app.ui.actions import ViewActions
from protomantis.app.ui.components.action_button import ActionButton


class ViewportToolbar(html.Div):
    def __init__(self, state: AppState, actions: ViewActions, view_ref: str) -> None:
        super().__init__(
            classes='viewport-toolbar',
            raw_attrs=['role="toolbar"', 'aria-label="View tools"', 'aria-orientation="vertical"'],
        )
        with self:
            ActionButton(
                icon='mdi-fit-to-screen-outline',
                label="'Fit view'",
                click=actions.fit_view,
                location='start',
            )
            v3.VDivider(classes='hairline')
            for name, icon, label in (
                ('iso', 'mdi-axis-arrow', 'Isometric view'),
                ('x', 'view-x', 'View along X'),
                ('y', 'view-y', 'View along Y'),
                ('z', 'view-z', 'View along Z'),
            ):
                ActionButton(
                    icon=icon,
                    label=f"'{label}'",
                    click=(actions.look_from, f"['{name}']"),
                    location='start',
                )
            v3.VDivider(classes='hairline')
            viewport = state.viewport.name
            for key, icon, on_label, off_label in (
                (viewport.axes_visible, 'mdi-compass-outline', 'Hide axes', 'Show axes'),
                (
                    viewport.parallel_projection,
                    'mdi-cube-scan',
                    'Switch to perspective',
                    'Switch to parallel projection',
                ),
                (viewport.edges_visible, 'mdi-grid', 'Hide edges', 'Show edges'),
            ):
                ActionButton(
                    icon=icon,
                    label=f"{key} ? '{on_label}' : '{off_label}'",
                    click=f'{key} = !{key}',
                    is_pressed=str(key),
                    location='start',
                )
            v3.VDivider(classes='hairline')
            ActionButton(
                icon='mdi-camera-outline',
                label="'Save screenshot'",
                click=(f"utils.protomantis.saveScreenshot('{view_ref}', {state.graph.name.name})"),
                location='start',
            )
