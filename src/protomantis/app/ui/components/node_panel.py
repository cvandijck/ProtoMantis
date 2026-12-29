"""The Node tab: everything about the selected node, with a control per input."""

import trame.widgets.vuetify3 as v3
from trame.widgets import html
from trame_server.utils.typed_state import TypedState

from protomantis.app.state import GraphState
from protomantis.app.ui.actions import GraphActions
from protomantis.app.ui.components.action_button import ActionButton
from protomantis.app.ui.components.section_toggle import SectionToggle
from protomantis.app.ui.components.value_editors import (
    AngleDial,
    ChoiceSelect,
    NumberInput,
    TextInput,
    ValueSlider,
    ValueSwitch,
    VectorInput,
)


class NodePanel(html.Div):
    def __init__(self, state: TypedState[GraphState], actions: GraphActions) -> None:
        super().__init__(classes='node-panel')
        self._state = state
        self._actions = actions
        selected = state.name.selected_ids
        # One node, or none while several or no nodes are selected
        shown_nodes = f'({selected}.length === 1 ? [{state.name.nodes}[{selected}[0]]] : [])'

        with self:
            with html.Div(v_for=f'node in {shown_nodes}.filter(Boolean)', key=('node.id',)):
                self._build_header()
                html.Div(
                    'Inputs',
                    v_if=('node.inputs.length',),
                    classes='section-label node-panel__label',
                )
                self._build_inputs("node.inputs.filter((item) => item.group === '')")
                self._build_input_groups()
                html.Div('Outputs', classes='section-label node-panel__label')
                with html.Div(
                    v_for='port in node.outputs',
                    key=('port.name',),
                    classes='output-row',
                    title=('port.type_label',),
                ):
                    html.Span(v_text=('port.label',))
                    html.Span(v_text=('port.summary',), classes='output-row__summary mono')
            html.Div(
                v_if=(f'{selected}.length !== 1',),
                v_text=(
                    f"{selected}.length ? {selected}.length + ' nodes selected.'"
                    " : 'Select a node to see and change its inputs.'",
                ),
                classes='node-panel__empty',
            )

    def _build_header(self) -> None:
        with html.Div(classes='node-panel__header'):
            v3.VIcon(icon=('node.icon',), size=18)
            html.Span(v_text=('node.name',), classes='node-panel__name')
            ActionButton(
                icon='mdi-content-duplicate',
                label="'Duplicate (Ctrl+D)'",
                click=(self._actions.duplicate_nodes, '[[node.id]]'),
            )
            ActionButton(
                icon='mdi-delete',
                label="'Remove (Delete)'",
                click=(self._actions.remove_items, '[[node.id], []]'),
            )
        html.Div(
            v_text=("node.component_id + ' · ' + node.milliseconds + ' ms'",),
            classes='node-panel__meta mono',
        )
        html.Div(
            v_if=('node.description',),
            v_text=('node.description',),
            classes='node-panel__description',
        )
        html.Div(
            v_if=('node.message',),
            v_text=('node.message',),
            classes=(
                "['node-panel__message',"
                " { 'node-panel__message--error': node.status === 'error' }]",
            ),
        )
        v3.VDivider(classes='hairline')

    def _build_input_groups(self) -> None:
        """The rarely used inputs. A closed group still shows those that affect the result."""
        open_groups = self._state.name.open_groups
        key = "node.component_id + '/' + group"
        is_open = f'{open_groups}.includes({key})'
        in_group = 'item.group === group'
        is_kept = '(item.sources.length || item.is_shown || item.is_changed)'
        num_closed = f'node.inputs.filter((item) => {in_group} && !{is_kept}).length'
        with html.Div(v_for='group in node.input_groups', key=('group',), classes='input-group'):
            SectionToggle(open_keys=str(open_groups), key=key, label='group', count=num_closed)
            self._build_inputs(
                f'node.inputs.filter((item) => {in_group} && ({is_open} || {is_kept}))'
            )

    def _build_inputs(self, ports: str) -> None:
        with html.Div(v_for=f'port in {ports}', key=('port.name',), classes='input-row'):
            self._build_input()

    def _build_input(self) -> None:
        is_free = '!port.sources.length'
        with html.Div(classes='input-row__header'):
            html.Span(
                v_text=('port.label',),
                title=("port.type_label + (port.description ? ': ' + port.description : '')",),
                classes='input-row__name',
            )
            html.Span(
                v_if=('port.sources.length',),
                v_text=("'from ' + port.sources.join(', ')",),
                classes='input-row__source',
            )
            html.Span(
                v_else_if=('!port.editor',),
                v_text=('port.type_label',),
                classes='input-row__source',
            )
            with v3.Template(v_else_if=("['number', 'slider', 'dial'].includes(port.editor)",)):
                with v3.Template(v_if=("port.editor === 'dial'",)):
                    AngleDial(self._state)
                NumberInput(self._state)
            with v3.Template(v_else_if=("port.editor === 'switch'",)):
                ValueSwitch(self._state)
            ActionButton(
                icon='mdi-pin',
                label="port.is_shown ? 'Take off the node' : 'Show on the node'",
                click=(self._actions.toggle_shown_input, '[node.id, port.name]'),
                is_pressed='port.is_shown',
                disabled=('!!port.sources.length',),
                location='start',
                classes='action-btn input-row__pin',
            )
        with v3.Template(v_if=(f"{is_free} && port.editor === 'slider'",)):
            ValueSlider(self._state)
        with v3.Template(v_if=(f"{is_free} && port.editor === 'vector'",)):
            VectorInput(self._state)
        with v3.Template(v_if=(f"{is_free} && port.editor === 'select'",)):
            ChoiceSelect(self._state)
        with v3.Template(v_if=(f"{is_free} && port.editor === 'text'",)):
            TextInput(self._state)
