"""The tools of the 3D view, in a column beside it."""

import trame.widgets.vuetify3 as v3
from trame.widgets import html

from protomantis.app.state import AppState
from protomantis.app.ui.actions import ViewActions
from protomantis.app.ui.components.action_button import ActionButton
from protomantis.app.ui.style import get_own_icon


class ViewportToolbar(html.Div):
    def __init__(self, state: AppState, actions: ViewActions, view_ref: str) -> None:
        super().__init__(
            classes='viewport-toolbar',
            raw_attrs=['role="toolbar"', 'aria-label="View tools"', 'aria-orientation="vertical"'],
        )
        with self:
            ActionButton(
                icon='mdi-fit-to-screen',
                label="'Fit view'",
                click=actions.fit_view,
                location='start',
            )
            v3.VDivider(classes='hairline')
            for name, label in (
                ('iso', 'Isometric view'),
                ('x', 'View from +X'),
                ('y', 'View from +Y'),
                ('z', 'View from +Z'),
            ):
                ActionButton(
                    icon=get_own_icon(f'view-{name}'),
                    label=f"'{label}'",
                    click=(actions.look_from, f"['{name}']"),
                    location='start',
                )
            v3.VDivider(classes='hairline')
            viewport = state.viewport.name
            self._build_toggle(key=str(viewport.axes_visible), icon='mdi-axis-arrow', noun='axes')
            # A choice between two equals, neither of them "on": the icon fills the current one
            is_parallel = str(viewport.parallel_projection)
            ActionButton(
                icon=(
                    f"{is_parallel} ? '{get_own_icon('projection-parallel')}'"
                    f" : '{get_own_icon('projection-perspective')}'",
                ),
                label=(
                    f"{is_parallel} ? 'Switch to perspective' : 'Switch to parallel projection'"
                ),
                click=f'{is_parallel} = !{is_parallel}',
                location='start',
            )
            self._build_toggle(
                key=str(viewport.edges_visible), icon=get_own_icon('edges'), noun='edges'
            )
            v3.VDivider(classes='hairline')
            ActionButton(
                icon='mdi-camera',
                label="'Save screenshot'",
                click=(f"utils.protomantis.saveScreenshot('{view_ref}', {state.graph.name.name})"),
                location='start',
            )

    def _build_toggle(self, key: str, icon: str, noun: str) -> None:
        ActionButton(
            icon=icon,
            label=f"{key} ? 'Hide {noun}' : 'Show {noun}'",
            click=f'{key} = !{key}',
            is_pressed=key,
            location='start',
        )
