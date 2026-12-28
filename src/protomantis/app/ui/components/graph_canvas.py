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
    ValueSlider,
    ValueSwitch,
    build_value_expression,
)
from protomantis.app.ui.scripts import CANVAS_REF
from protomantis.graph.graph import Node, Wire

_NODE_TYPE = 'component'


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
            raw_attrs=[
                "@dblclick=\"$event.target.closest('.vue-flow__pane')"
                ' && utils.protomantis.openSearch($event)"'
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
                    ':min-zoom="0.2"',
                    ':max-zoom="2"',
                    ':connection-radius="24"',
                    'connection-mode="strict"',
                ],
            )
            # In place of the editor's own handlers, which change its copy of the graph
            self._editor.connect = (actions.connect, '[$event]')  # type: ignore
            self._editor.nodes_change = 'utils.protomantis.onNodesChange($event)'  # type: ignore
            self._editor.edges_change = ''  # type: ignore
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
            self._build_search(library_state)

    def sync(self, nodes: list[Node], wires: list[Wire], selected_ids: list[str]) -> None:
        """Draw these nodes and wires in place of the ones before."""
        # The nodes' contents first, so that the wires find their ports
        self.server.state.flush()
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
                " { 'graph-node--selected': flowNode.selected }]",
            ),
        ):
            with html.Div(classes='graph-node__header', title=('node.description',)):
                v3.VIcon(icon=('node.icon',))
                html.Span(v_text=('node.name',), classes='graph-node__name')
                ActionButton(
                    v_if=('node.has_preview',),
                    icon=("node.is_previewed ? 'mdi-eye-outline' : 'mdi-eye-off-outline'",),
                    label="node.is_previewed ? 'Hide in the 3D view' : 'Show in the 3D view'",
                    click=(self._actions.toggle_preview, '[node.id]'),
                    is_pressed='node.is_previewed',
                    classes='action-btn graph-node__eye nodrag',
                )
            self._build_ports()
            self._build_hidden_count()
            self._build_widget()
            html.Div(
                v_if=("node.status === 'error'",),
                v_text=('node.message',),
                title=('node.message',),
                classes='graph-node__message',
            )

    def _build_ports(self) -> None:
        with html.Div(classes='graph-node__ports'):
            with html.Div():
                with html.Div(
                    v_for='port in node.inputs.filter((item) => item.is_shown)',
                    key=('port.name',),
                    title=('port.type_label',),
                    classes=(
                        "['graph-node__port', port.sources.length"
                        " ? 'graph-node__port--wired' : 'graph-node__port--unwired']",
                    ),
                ):
                    flow.Handle(position='left', type='target', id=('port.name',))
                    html.Span(v_text=('port.label',))
            with html.Div():
                with html.Div(
                    v_for='port in node.outputs',
                    key=('port.name',),
                    title=("port.type_label + ': ' + port.summary",),
                    classes='graph-node__port graph-node__port--output',
                ):
                    html.Span(v_text=('port.label',))
                    flow.Handle(position='right', type='source', id=('port.name',))

    def _build_hidden_count(self) -> None:
        """How many inputs only the Node tab shows, and how many of those are changed."""
        hidden = 'node.inputs.filter((item) => !item.is_shown)'
        num_changed = f'{hidden}.filter((item) => item.is_changed).length'
        html.Div(
            v_if=(f'!node.widget && {hidden}.length',),
            v_text=(
                f"'+ ' + {hidden}.length + ' more'"
                f" + ({num_changed} ? ', ' + {num_changed} + ' changed' : '')",
            ),
            title='In the Node tab',
            classes='graph-node__hidden',
        )

    def _build_widget(self) -> None:
        value_port = "port in node.inputs.filter((item) => item.name === 'value')"
        value = build_value_expression(self._state)
        with html.Div(
            v_if=("node.widget === 'slider' || node.widget === 'toggle'",),
            classes='graph-node__widget nodrag',
        ):
            with v3.Template(v_for=value_port, key=('port.name',)):
                with v3.Template(v_if=("node.widget === 'slider'",)):
                    ValueSlider(self._state)
                    html.Span(
                        v_text=(f'Number({value}).toFixed(port.step >= 1 ? 0 : 2)',),
                        classes='graph-node__value mono',
                    )
                with v3.Template(v_else=True):
                    ValueSwitch(self._state)
        html.Div(
            v_if=("node.widget === 'panel' && node.text.length",),
            v_text=("node.text.join('\\n')",),
            classes='graph-node__widget graph-node__text mono nodrag nowheel',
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
