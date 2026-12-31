"""The title bar: the drawer, the graph's name and file, undo, the accent and the theme."""

import trame.widgets.vuetify3 as v3
from trame.widgets import html

from protomantis.app.examples import list_examples
from protomantis.app.state import AppState
from protomantis.app.ui.actions import GraphActions
from protomantis.app.ui.components.action_button import ActionButton
from protomantis.app.ui.scripts import (
    FILE_INPUT_REF,
    build_choose_accent_expression,
    build_toggle_theme_expression,
)
from protomantis.app.ui.themes import ACCENTS

TITLE = 'ProtoMantis'


class TitleBar(v3.VAppBar):
    def __init__(self, state: AppState, actions: GraphActions) -> None:
        super().__init__(density='compact', flat=True, border=True, classes='title-bar')
        self._state = state
        self._actions = actions
        layout = state.layout.name
        graph = state.graph.name

        with self:
            with v3.Template(v_slot_prepend=True):
                ActionButton(
                    icon='mdi-menu',
                    label=f"{layout.drawer} ? 'Hide the panels' : 'Show the panels'",
                    click=f'{layout.drawer} = !{layout.drawer}',
                    classes='',
                )
                html.Img(
                    src=(f'utils.protomantis.getLogo({layout.accent})',), alt='', classes='app-logo'
                )
            v3.VToolbarTitle(TITLE)
            html.Span(
                classes='title-bar__unsaved',
                # Keeps its room while hidden, so that the name stays in place
                style=(f"{{ visibility: {graph.has_unsaved_changes} ? 'visible' : 'hidden' }}",),
                raw_attrs=['title="Unsaved changes"', 'role="img"', 'aria-label="Unsaved changes"'],
            )
            html.Input(
                classes='bare-input title-bar__name',
                value=(graph.name,),
                change=(actions.rename_document, '[$event.target.value]'),
                raw_attrs=['aria-label="Name of the graph"', 'spellcheck="false"'],
            )
            v3.VSpacer()
            with v3.Template(v_slot_append=True):
                ActionButton(
                    icon='mdi-undo',
                    label="'Undo (Ctrl+Z)'",
                    click=actions.undo,
                    disabled=(f'!{graph.can_undo}',),
                    classes='',
                )
                ActionButton(
                    icon='mdi-redo',
                    label="'Redo (Ctrl+Shift+Z)'",
                    click=actions.redo,
                    disabled=(f'!{graph.can_redo}',),
                    classes='',
                )
                self._build_file_menu()
                ActionButton(
                    icon='mdi-graph',
                    label=f"{layout.graph_open} ? 'Hide the graph' : 'Show the graph'",
                    click=f'{layout.graph_open} = !{layout.graph_open}',
                    color=(f"{layout.graph_open} ? 'primary' : ''",),
                    is_pressed=str(layout.graph_open),
                    classes='',
                )
                self._build_accent_menu()
                ActionButton(
                    icon='mdi-lightbulb',
                    label=(
                        f"{layout.dark_theme} ? 'Switch to the light theme'"
                        " : 'Switch to the dark theme'"
                    ),
                    click=build_toggle_theme_expression(str(layout.dark_theme)),
                    classes='',
                )

    def _build_file_menu(self) -> None:
        html.Input(
            ref=FILE_INPUT_REF,
            type='file',
            accept='.yaml,.yml,.json',
            classes='title-bar__file',
            change='utils.protomantis.openInputFile($event)',
        )
        with v3.VMenu(location='bottom end', offset=4):
            with v3.Template(v_slot_activator='{ props }'):
                with v3.VBtn(
                    icon=True,
                    variant='text',
                    v_bind='props',
                    raw_attrs=['aria-label="Graph files"'],
                ):
                    v3.VIcon('mdi-file')
                    v3.VTooltip(text='Graph files', activator='parent', location='bottom')
            with v3.VCard(flat=True, classes='popup-menu'), v3.VList(density='compact'):
                v3.VListItem('New', click=self._actions.create_document)
                v3.VListItem('Open…', click='utils.protomantis.openFile()')
                with v3.VListItem('Save', click='utils.protomantis.saveFile()'):
                    with v3.Template(v_slot_append=True):
                        html.Span('Ctrl+S', classes='popup-menu__shortcut')
                # Without files to write to, each save is a new download already
                with v3.VListItem(
                    'Save as…',
                    v_if='utils.protomantis.canWriteFiles',
                    click='utils.protomantis.saveFile(true)',
                ):
                    with v3.Template(v_slot_append=True):
                        html.Span('Ctrl+Shift+S', classes='popup-menu__shortcut')
                v3.VDivider(classes='hairline my-1')
                html.Div('Examples', classes='section-label')
                for name in list_examples():
                    v3.VListItem(
                        name,
                        click=(
                            f"trigger('{self.server.trigger_name(self._actions.open_example)}', "
                            f"['{name}']).then(() => utils.protomantis.fitNewGraph())"
                        ),
                    )

    def _build_accent_menu(self) -> None:
        accent_key = str(self._state.layout.name.accent)
        with v3.VMenu(location='bottom end', offset=4):
            with v3.Template(v_slot_activator='{ props }'):
                with v3.VBtn(
                    icon=True,
                    variant='text',
                    v_bind='props',
                    raw_attrs=['aria-label="Accent color"'],
                ):
                    v3.VIcon('mdi-palette')
                    v3.VTooltip(text='Accent color', activator='parent', location='bottom')
            with v3.VCard(flat=True, classes='popup-menu'), v3.VList(density='compact'):
                for name in ACCENTS:
                    with v3.VListItem(
                        name.capitalize(),
                        active=(f"{accent_key} === '{name}'",),
                        click=build_choose_accent_expression(accent_key=accent_key, accent=name),
                    ):
                        with v3.Template(v_slot_prepend=True):
                            html.Img(
                                src=(f"utils.protomantis.getLogo('{name}')",),
                                alt='',
                                classes='app-logo accent-menu__logo',
                            )
