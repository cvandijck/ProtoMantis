"""The canvas: the graph as nodes and wires, drawn by Vue Flow through trame-flow."""

from typing import Any

import trame.widgets.vuetify3 as v3
from trame.widgets import flow, html
from trame_server.utils.typed_state import TypedState

from protomantis.app.state import GraphState, LibraryState
from protomantis.app.ui.actions import GraphActions
from protomantis.app.ui.components.action_button import ActionButton
from protomantis.app.ui.components.library_panel import ComponentRow
from protomantis.app.ui.components.value_editors import (
    AngleDial,
    ChoiceSelect,
    NumberInput,
    TextInput,
    ValueSlider,
    ValueSwitch,
    VectorInput,
    build_value_expression,
)
from protomantis.app.ui.scripts import CANVAS_REF
from protomantis.graph.graph import Node, Wire

_NODE_TYPE = 'component'
# Client expression: the inputs that a node leaves out until it is unfolded. The value of a
# slider, dial or toggle is not one of them, as the node has a control for it.
_HIDDEN_INPUTS = (
    "node.inputs.filter((item) => !item.is_shown && !(item.name === 'value'"
    " && ['slider', 'dial', 'toggle'].includes(node.widget)))"
)


class GraphCanvas(html.Div):
    """Draws the graph and turns gestures into edits.

    Vue Flow holds where the nodes are and which are selected. What a node shows comes from
    ``GraphState.nodes``, so a new value does not draw the graph again. The server decides on every
    edit: Vue Flow never adds or removes anything by itself (ADR 0003).
    """

    def __init__(
        self,
        state: TypedState[GraphState],
        library_state: TypedState[LibraryState],
        actions: GraphActions,
        **kwargs,
    ) -> None:
        super().__init__(
            classes='graph-canvas',
            # The nodes and wires are inside the pane too: only the pane itself is empty canvas
            raw_attrs=[
                "@dblclick=\"$event.target.matches('.vue-flow__pane')"
                ' && utils.protomantis.openSearch($event)"',
                '@mousedown.capture="utils.protomantis.pickUpWire($event)"',
                '@touchstart.capture="utils.protomantis.pickUpWire($event)"',
            ],
            **kwargs,
        )
        self._state = state
        self._actions = actions

        with self:
            self._editor = flow.NodeEditor(
                ref=CANVAS_REF,
                raw_attrs=[
                    ':delete-key-code="null"',
                    ':zoom-on-double-click="false"',
                    ':min-zoom="0.05"',
                    ':max-zoom="2"',
                    ':connection-radius="24"',
                    'connection-mode="strict"',
                    ':edges-updatable="true"',
                    '@vue:mounted="utils.protomantis.strengthenPinchZoom()"',
                ],
            )
            # In place of the editor's own handlers, which change its copy of the graph
            self._editor.connect = (actions.connect, '[$event]')  # type: ignore
            self._editor.nodes_change = 'utils.protomantis.onNodesChange($event)'  # type: ignore
            self._editor.edges_change = ''  # type: ignore
            self._editor.edge_update_start = 'utils.protomantis.onWireMoveStart()'
            self._editor.edge_update = 'utils.protomantis.onWireMove($event)'
            self._editor.edge_update_end = 'utils.protomantis.onWireMoveEnd($event)'
            self._editor.node_drag_stop = 'utils.protomantis.onDragStop($event)'  # type: ignore
            self._editor.pane_click = 'utils.protomantis.closeSearch()'
            with self._editor:
                flow.Background(gap=24, size=1.5)
                with flow.CustomNode(_NODE_TYPE, var_name='flowNode'):
                    self._build_node()

            with html.Div(
                v_if=(f'!Object.keys({state.name.nodes}).length',), classes='graph-canvas__hint'
            ):
                html.Div('Double-click to add a component,')
                html.Div('or pick one from the Components tab.')
            self._build_toolbar()
            self._build_search(library_state)

    def sync(self, nodes: list[Node], wires: list[Wire], selected_ids: list[str]) -> None:
        """Draw these nodes and wires in place of the ones before."""
        # The nodes' contents first, so that the wires find their ports
        self.server.state.flush()
        components = {node.id: node.component for node in nodes}
        graph: dict[str, Any] = {
            'nodes': [
                {
                    'id': node.id,
                    'type': _NODE_TYPE,
                    'position': {'x': node.x, 'y': node.y},
                    'selected': node.id in selected_ids,
                }
                for node in nodes
            ],
            'edges': [
                {
                    'id': wire.id,
                    'type': 'default',
                    'class': 'kind--'
                    + components[wire.source].get_output(wire.source_port).type.kind.value,
                    'source': wire.source,
                    'sourceHandle': wire.source_port,
                    'target': wire.target,
                    'targetHandle': wire.target_port,
                }
                for wire in wires
            ],
        }
        # Vue Flow measures the nodes, so they go without the size that the type asks for
        self._editor.graph = graph  # type: ignore

    def _build_node(self) -> None:
        with html.Div(
            v_for=f'node in [{self._state.name.nodes}[flowNode.id]].filter(Boolean)',
            key=('node.id',),
            classes=(
                "['graph-node', 'graph-node--' + node.status,"
                " { 'graph-node--selected': flowNode.selected,"
                f" 'graph-node--unfolded': {self._build_unfolded_expression()} }}]",
            ),
        ):
            self._build_widget_row()
            with html.Div(v_else=True, classes='graph-node__header', title=('node.description',)):
                v3.VIcon(icon=('node.icon',))
                html.Span(v_text=('node.name',), classes='graph-node__name')
                ActionButton(
                    v_if=('node.has_preview',),
                    icon=("node.is_previewed ? 'mdi-eye' : 'mdi-eye-off'",),
                    label="node.is_previewed ? 'Hide in the 3D view' : 'Show in the 3D view'",
                    click=(self._actions.toggle_preview, '[node.id]'),
                    is_pressed='node.is_previewed',
                    classes='action-btn graph-node__header-btn nodrag',
                )
                self._build_main_output()
            self._build_dial()
            self._build_ports()
            self._build_fold_toggle()
            html.Div(
                v_if=("node.widget === 'panel' && node.text.length",),
                v_text=("node.text.join('\\n')",),
                classes='graph-node__text mono nodrag nowheel',
            )
            html.Div(
                v_if=("node.status === 'error'",),
                v_text=('node.message',),
                title=('node.message',),
                classes='graph-node__message',
            )

    def _build_widget_row(self) -> None:
        """A slider or toggle in place of the header; the icon is there to drag the node by."""
        value = build_value_expression(self._state)
        with html.Div(
            v_if=("node.widget === 'slider' || node.widget === 'toggle'",),
            classes='graph-node__header graph-node__header--widget',
        ):
            v3.VIcon(icon=('node.icon',), title=("node.name + ': ' + node.description",))
            with v3.Template(
                v_for="port in node.inputs.filter((item) => item.name === 'value')",
                key=('port.name',),
            ):
                with v3.Template(v_if=("node.widget === 'slider'",)):
                    ValueSlider(self._state, classes='nodrag')
                    with html.Div(classes='graph-node__editor nodrag'):
                        NumberInput(self._state)
                with v3.Template(v_else=True):
                    html.Span(v_text=(f"{value} ? 'On' : 'Off'",), classes='graph-node__name')
                    ValueSwitch(self._state, classes='nodrag')
            is_unfolded = self._build_unfolded_expression()
            ActionButton(
                v_if=(f"node.widget === 'slider' && {_HIDDEN_INPUTS}.length",),
                icon=(f"{is_unfolded} ? 'mdi-chevron-up' : 'mdi-chevron-down'",),
                label=f"{is_unfolded} ? 'Hide the range and step' : 'Set the range and step'",
                click=self._build_fold_expression(),
                raw_attrs=[f':aria-expanded="{is_unfolded}"'],
                classes='action-btn graph-node__header-btn nodrag',
            )
            self._build_main_output()

    def _build_dial(self) -> None:
        """The large dial of an angle node, under its header."""
        with html.Div(
            v_for=(
                "port in node.inputs.filter((item) => node.widget === 'dial'"
                " && item.name === 'value')"
            ),
            key=('port.name',),
            classes='graph-node__dial nodrag',
        ):
            AngleDial(self._state, is_large=True)
            with html.Div(classes='graph-node__editor'):
                NumberInput(self._state)

    def _build_main_output(self) -> None:
        """The port of the first output, on the edge of the header."""
        with html.Div(
            v_for='port in node.outputs.slice(0, 1)',
            key=('port.name',),
            title=("port.label + ' · ' + port.type_label + ': ' + port.summary",),
            classes=("['graph-node__main-output', 'kind--' + port.kind]",),
        ):
            flow.Handle(position='right', type='source', id=('port.name',))

    def _build_ports(self) -> None:
        # The others come after the ones that were there, so that unfolding moves no port
        main_inputs = 'node.inputs.filter((item) => item.is_shown)'
        other_inputs = f'({self._build_unfolded_expression()} ? {_HIDDEN_INPUTS} : [])'
        shown_inputs = f'[...{main_inputs}, ...{other_inputs}]'
        with html.Div(
            v_if=(f'node.outputs.length > 1 || {shown_inputs}.length',),
            classes='graph-node__ports',
        ):
            with html.Div(
                v_for='port in node.outputs.slice(1)',
                key=("'output ' + port.name",),
                title=("port.type_label + ': ' + port.summary",),
                classes=("['graph-node__port', 'graph-node__port--output', 'kind--' + port.kind]",),
            ):
                html.Span(v_text=('port.label',))
                flow.Handle(position='right', type='source', id=('port.name',))
            with html.Div(
                v_for=f'(port, index) in {shown_inputs}',
                key=("'input ' + port.name",),
                classes=(
                    "['graph-node__port', 'kind--' + port.kind,"
                    " { 'graph-node__port--wired': port.sources.length,"
                    f" 'graph-node__port--unfolded': index && index === {main_inputs}.length }}]",
                ),
            ):
                flow.Handle(position='left', type='target', id=('port.name',))
                html.Span(
                    v_text=('port.label',),
                    title=("port.type_label + (port.description ? ': ' + port.description : '')",),
                )
                self._build_editor()

    def _build_editor(self) -> None:
        """The value of ``port``, to edit in place; a wired input has none."""
        with html.Div(
            v_if=('port.editor && !port.sources.length',), classes='graph-node__editor nodrag'
        ):
            ValueSlider(self._state, v_if=("port.editor === 'slider'",))
            with v3.Template(v_if=("port.editor === 'dial'",)):
                AngleDial(self._state)
            with v3.Template(v_if=("['number', 'slider', 'dial'].includes(port.editor)",)):
                NumberInput(self._state)
            with v3.Template(v_else_if=("port.editor === 'switch'",)):
                ValueSwitch(self._state)
            with v3.Template(v_else_if=("port.editor === 'vector'",)):
                VectorInput(self._state)
            with v3.Template(v_else_if=("port.editor === 'select'",)):
                ChoiceSelect(self._state)
            with v3.Template(v_else=True):
                TextInput(self._state)

    def _build_unfolded_expression(self) -> str:
        return f'{self._state.name.unfolded_ids}.includes(node.id)'

    def _build_fold_expression(self) -> str:
        """Client expression: unfold the node, or fold it again."""
        unfolded_ids = self._state.name.unfolded_ids
        return (
            f'{unfolded_ids} = {self._build_unfolded_expression()}'
            f' ? {unfolded_ids}.filter((id) => id !== node.id) : [...{unfolded_ids}, node.id]'
        )

    def _build_fold_toggle(self) -> None:
        """Unfolds the inputs that the node leaves out; tells how many, and how many are changed."""
        is_unfolded = self._build_unfolded_expression()
        num_changed = f'{_HIDDEN_INPUTS}.filter((item) => item.is_changed).length'
        with html.Button(
            v_if=(f"!['slider', 'toggle'].includes(node.widget) && {_HIDDEN_INPUTS}.length",),
            type='button',
            click=self._build_fold_expression(),
            raw_attrs=[f':aria-expanded="{is_unfolded}"'],
            classes='graph-node__fold',
        ):
            v3.VIcon(icon=(f"{is_unfolded} ? 'mdi-chevron-up' : 'mdi-chevron-down'",))
            html.Span(v_text=(f"{is_unfolded} ? 'Less' : {_HIDDEN_INPUTS}.length + ' more'",))
            html.Span(
                v_if=(f'!{is_unfolded} && {num_changed}',),
                v_text=(f"{num_changed} + ' changed'",),
                classes='graph-node__changed',
            )

    def _build_toolbar(self) -> None:
        with html.Div(
            classes='canvas-toolbar',
            raw_attrs=['role="toolbar"', 'aria-label="Canvas tools"'],
        ):
            for icon, label, function in (
                ('mdi-magnify-minus', 'Zoom out', 'zoomOut'),
                ('mdi-magnify-plus', 'Zoom in', 'zoomIn'),
                ('mdi-fit-to-screen', 'Fit graph', 'fitCanvas'),
            ):
                ActionButton(
                    icon=icon,
                    label=f"'{label}'",
                    click=f'utils.protomantis.{function}()',
                    location='top',
                )

    def _build_search(self, library_state: TypedState[LibraryState]) -> None:
        search, query = self._state.name.search, self._state.name.search_query
        results = f'utils.protomantis.searchLibrary({library_state.name.entries}, {query})'
        with html.Div(
            v_if=(search,),
            classes='popup-menu canvas-search',
            style=(f"{{ left: {search}.x + 'px', top: {search}.y + 'px' }}",),
        ):
            html.Input(
                v_model=(query,),
                classes='bare-input canvas-search__input',
                placeholder='Search components',
                raw_attrs=[
                    '@vue:mounted="({ el }) => el.focus()"',
                    f'@keydown.enter="utils.protomantis.addSearchedNode({results}[0])"',
                    'aria-label="Search components"',
                ],
            )
            with html.Div(classes='canvas-search__list'):
                ComponentRow(
                    entry='entry',
                    click='utils.protomantis.addSearchedNode(entry)',
                    has_category=True,
                    v_for=f'(entry, index) in {results}',
                    key=('entry.id',),
                    classes=("['component-row', { 'component-row--first': index === 0 }]",),
                )
