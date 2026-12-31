"""Editing the graph: each edit changes it, runs what depends on the edit and shows the result."""

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from yaml import YAMLError

from protomantis.app.controller.view import ViewController
from protomantis.app.examples import load_example
from protomantis.app.history import GraphFile, History, HistoryStep
from protomantis.app.node_view import build_node_view
from protomantis.app.scene import GraphScene
from protomantis.app.state import AppState
from protomantis.components.library import ComponentLibrary
from protomantis.graph.document import GraphDocument, build_document, build_graph
from protomantis.graph.evaluation import GraphEvaluator
from protomantis.graph.graph import Graph, GraphError, Node, Wire

LOGGER = logging.getLogger(__name__)

# How far a copy lies from its original, on the canvas.
DUPLICATE_OFFSET = 32.0
# The most missing components that the message on opening a graph names.
MAX_REPORTED_NAMES = 3


class GraphController:
    """Owns the graph that is open. The canvas, the panels and the title bar call it."""

    def __init__(
        self,
        state: AppState,
        library: ComponentLibrary,
        scene: GraphScene,
        view: ViewController,
    ) -> None:
        self._state = state.graph
        self._layout_state = state.layout
        self._library = library
        self._scene = scene
        self._view = view
        self._graph = Graph()
        self._evaluator = GraphEvaluator(self._graph)
        self._history = History()
        self._first_document = GraphDocument()
        self._file = GraphFile(saved_document=self._first_document)
        self._is_restorable = False
        self._sync_canvas: Callable[[list[Node], list[Wire], list[str]], None] | None = None

    @property
    def graph(self) -> Graph:
        return self._graph

    def register_canvas(
        self, sync_canvas: Callable[[list[Node], list[Wire], list[str]], None]
    ) -> None:
        """Set what draws the nodes and wires, with the ids of the selected nodes."""
        self._sync_canvas = sync_canvas
        self._show(is_structure_changed=True)

    # ── Edits ─────────────────────────────────────────────────────────────────────────────────

    def add_node(self, component_id: str, x: float, y: float) -> None:
        try:
            component = self._library.get_component(component_id)
        except KeyError as error:
            self._report(str(error.args[0]))
            return
        self._record()
        node = self._graph.add_node(component=component, x=x, y=y)
        self._show(is_structure_changed=True, selected_ids=[node.id])

    def remove_items(self, node_ids: list[str], wire_ids: list[str]) -> None:
        self._record()
        for wire_id in wire_ids:
            wire = self._graph.remove_wire(wire_id)
            if wire is not None:
                self._evaluator.invalidate(wire.target)
                self._restore_preview(wire.source)
        for node_id in node_ids:
            if node_id not in self._graph:
                continue
            sources = {wire.source for wire in self._graph.list_wires_to(node_id)}
            self._evaluator.invalidate(node_id)
            self._graph.remove_node(node_id)
            for source in sources:
                self._restore_preview(source)
        self._show(is_structure_changed=True, selected_ids=[])

    def duplicate_nodes(self, node_ids: list[str]) -> None:
        """Copy nodes with their values, and the wires that run into them."""
        self._record()
        copies = {}
        for node_id in node_ids:
            original = self._graph.get_node(node_id)
            copy = self._graph.add_node(
                component=original.component,
                x=original.x + DUPLICATE_OFFSET,
                y=original.y + DUPLICATE_OFFSET,
            )
            copy.values = dict(original.values)
            copy.shown_inputs = set(original.shown_inputs)
            copies[node_id] = copy.id
        for wire in self._graph.wires:
            if wire.target in copies:
                self._graph.add_wire(
                    source=copies.get(wire.source, wire.source),
                    source_port=wire.source_port,
                    target=copies[wire.target],
                    target_port=wire.target_port,
                )
        self._show(is_structure_changed=True, selected_ids=list(copies.values()))

    def connect(self, connection: dict[str, str]) -> None:
        """Add the wire that a person drew, as the canvas describes it."""
        previous = self._build_step()
        try:
            wire = self._graph.add_wire(
                source=connection['source'],
                source_port=connection['sourceHandle'],
                target=connection['target'],
                target_port=connection['targetHandle'],
            )
        except GraphError as error:
            self._report(str(error))
            return
        self._history.record(previous)
        self._evaluator.invalidate(wire.target)
        self._hide_preview(wire.source)
        self._show(is_structure_changed=True)

    def move_wire(self, wire_id: str, connection: dict[str, str]) -> None:
        """Put the end of a wire on another port, as the canvas describes the new connection."""
        old_wire = next((wire for wire in self._graph.wires if wire.id == wire_id), None)
        # Another browser may have removed it during the drag
        if old_wire is None:
            return
        previous = self._build_step()
        try:
            new_wire = self._graph.move_wire(
                wire_id=wire_id,
                source=connection['source'],
                source_port=connection['sourceHandle'],
                target=connection['target'],
                target_port=connection['targetHandle'],
            )
        except GraphError as error:
            self._report(str(error))
            return
        if new_wire == old_wire:
            return
        self._history.record(previous)
        self._evaluator.invalidate(old_wire.target)
        self._evaluator.invalidate(new_wire.target)
        if new_wire.source != old_wire.source:
            self._restore_preview(old_wire.source)
            self._hide_preview(new_wire.source)
        self._show(is_structure_changed=True)

    def move_nodes(self, positions: dict[str, dict[str, float]]) -> None:
        self._record()
        for node_id, position in positions.items():
            node = self._graph.get_node(node_id)
            node.x, node.y = position['x'], position['y']
        self._update_document_state()
        # The browser that moved them has them there already, but not the next one to load the page
        if self._sync_canvas is not None:
            self._sync_canvas(
                self._graph.nodes, self._graph.wires, list(self._state.data.selected_ids)
            )

    def set_input(self, node_id: str, input_name: str, value: Any) -> None:
        """Type a value into an input; ``None`` or an empty text brings back the default."""
        # The browser can still send a value for a node that was just removed
        if node_id not in self._graph:
            return
        self._record(merge_key=f'{node_id}.{input_name}')
        node = self._graph.get_node(node_id)
        node.component.get_input(input_name)
        if value is None or value == '':
            node.values.pop(input_name, None)
        else:
            node.values[input_name] = value
        self._evaluator.invalidate(node_id)
        self._show(is_structure_changed=False)

    def toggle_preview(self, node_id: str) -> None:
        self._record()
        node = self._graph.get_node(node_id)
        node.is_previewed = not node.is_previewed
        self._show(is_structure_changed=False)

    def toggle_shown_input(self, node_id: str, input_name: str) -> None:
        """Show an input on its node, or keep it to the Node tab. A wired input stays."""
        node = self._graph.get_node(node_id)
        wires = self._graph.list_wires_to(node_id)
        if any(wire.target_port == input_name for wire in wires):
            return
        self._record()
        node.shown_inputs ^= {input_name}
        self._show(is_structure_changed=True)

    # ── Documents ─────────────────────────────────────────────────────────────────────────────

    def undo(self) -> None:
        if self._history.can_undo:
            self._load_step(self._history.undo(self._build_step()))

    def redo(self) -> None:
        if self._history.can_redo:
            self._load_step(self._history.redo(self._build_step()))

    def create_document(self) -> None:
        self._record()
        self._load_document(GraphDocument(), is_fitted=True)

    def rename_document(self, name: str) -> None:
        self._record()
        self._state.data.name = name
        self._update_document_state()

    def open_document(self, content: str, path: Path | None = None) -> str | None:
        """Open a graph from the text of its file; return the id of the file if it is a graph."""
        try:
            document = GraphDocument.from_yaml(content)
        except (YAMLError, ValidationError) as error:
            LOGGER.info('Not a graph file: %s', error)
            self._report("Can't open the file: it is not a ProtoMantis graph")
            return None
        previous = self._build_step()
        if not self._load_document(document, is_fitted=True):
            return None
        self._file.path = path
        self._history.record(previous)
        self._update_document_state()
        return self._file.id

    def open_example(self, name: str) -> None:
        self._record()
        self._load_document(load_example(name), is_fitted=True)

    def start_session(self, is_restorable: bool) -> None:
        """Make the open graph the first, so that undo does not go back past it.

        ``is_restorable`` tells whether the graph that a browser kept may take its place.
        """
        self._history.clear()
        self._first_document = self._build_document()
        self._is_restorable = is_restorable
        self._state.data.kept_document = ''
        self._update_document_state()

    def restore_document(self, content: str) -> bool:
        """Go on with the graph that a browser kept, unless this session has one to go on with."""
        if not self._is_restorable or self._state.data.kept_document:
            return False
        try:
            document = GraphDocument.model_validate_json(content)
        except ValidationError as error:
            LOGGER.info('Not a kept graph: %s', error)
            self._report("Can't restore your last graph: this version can't read it")
            return False
        if not self._load_document(document, is_fitted=True):
            return False
        # Its file is out of reach, and may be older than what was kept
        self._file.saved_document = GraphDocument()
        self._history.clear()
        self._update_document_state()
        return True

    def serialize_document(self, file_name: str = '') -> str:
        """The text of the open graph's file: YAML, unless the name is that of a JSON file."""
        document = self._build_document()
        if file_name.lower().endswith('.json'):
            return document.model_dump_json(indent=2, exclude_none=True)
        return document.to_yaml()

    def save_to_path(self) -> None:
        """Write the graph to the file that the command line named."""
        path = self._file.path
        if path is None:
            return
        try:
            path.write_text(self.serialize_document(path.name), encoding='utf-8')
        except OSError as error:
            self._report(f"Can't save the file: {error}")
            return
        self._file.saved_document = self._build_document()
        self._update_document_state()
        self._report(f'Saved to {path.name}')

    def confirm_saved(self, file_id: str, content: str) -> None:
        """Take note that the browser wrote this text to a file of its own."""
        # Another browser may have opened another graph meanwhile
        if file_id != self._file.id:
            return
        self._file.saved_document = GraphDocument.from_yaml(content)
        self._file.path = None
        self._update_document_state()

    def _build_document(self) -> GraphDocument:
        return build_document(graph=self._graph, name=self._state.data.name)

    def _build_step(self) -> HistoryStep:
        return HistoryStep(document=self._build_document(), file=self._file)

    def _load_step(self, step: HistoryStep) -> None:
        if self._load_document(step.document):
            self._file = step.file
            self._update_document_state()

    def _load_document(self, document: GraphDocument, is_fitted: bool = False) -> bool:
        """Replace the graph by that of a document, with a file of its own.

        Returns whether the document was valid.
        """
        try:
            graph = build_graph(document=document, get_component=self._library.get_component)
        except GraphError as error:
            self._report(str(error))
            return False
        self._graph = graph
        self._evaluator = GraphEvaluator(graph)
        self._state.data.name = document.name
        self._file = GraphFile(saved_document=self._build_document())
        if is_fitted:
            # Another graph, whose nodes can have the same ids
            self._state.data.unfolded_ids = []
        selected_ids = [node_id for node_id in self._state.data.selected_ids if node_id in graph]
        self._show(is_structure_changed=True, selected_ids=selected_ids, is_fitted=is_fitted)
        if is_fitted:
            self._report_missing_components()
        return True

    def _report_missing_components(self) -> None:
        names = list(
            dict.fromkeys(n for node in self._graph.nodes for n in node.component.missing_names)
        )
        if not names:
            return
        num_left_out = len(names) - MAX_REPORTED_NAMES
        text = ', '.join(names[:MAX_REPORTED_NAMES])
        if num_left_out > 0:
            text += f' and {num_left_out} more'
        self._report(f'Missing: {text}. Their values and wires are kept.')

    # ── Showing the result ────────────────────────────────────────────────────────────────────

    def _record(self, merge_key: str | None = None) -> None:
        self._history.record(self._build_step(), merge_key=merge_key)

    def _hide_preview(self, node_id: str) -> None:
        """Hide a node that goes into another: it is a step on the way, not the result."""
        if self._scene.has_preview(node_id):
            self._graph.get_node(node_id).is_previewed = False

    def _restore_preview(self, node_id: str) -> None:
        """Show a node again once nothing uses it: connecting it had hidden it."""
        if node_id in self._graph and not self._graph.list_wires_from(node_id):
            self._graph.get_node(node_id).is_previewed = True

    def _report(self, message: str) -> None:
        self._state.data.message = message
        self._state.data.has_message = True

    def _update_document_state(self) -> None:
        state = self._state.data
        state.can_undo = self._history.can_undo
        state.can_redo = self._history.can_redo
        document = self._build_document()
        state.file_id = self._file.id
        state.has_path = self._file.path is not None
        state.has_unsaved_changes = document != self._file.saved_document
        # A graph that was only looked at does not replace the one that the browser keeps
        if state.kept_document or document != self._first_document:
            state.kept_document = document.model_dump_json(exclude_none=True)

    def _show(
        self,
        is_structure_changed: bool,
        selected_ids: list[str] | None = None,
        is_fitted: bool = False,
    ) -> None:
        """Run what is out of date, and bring the canvas, the panels and the 3D view up to date.

        ``is_structure_changed`` tells that nodes, wires or ports were added or removed, which the
        canvas has to draw again.
        """
        was_empty = self._scene.is_empty
        self._evaluator.evaluate()
        self._scene.update(nodes=self._graph.nodes, get_result=self._evaluator.get_result)

        state = self._state.data
        if selected_ids is not None:
            state.selected_ids = selected_ids
        state.nodes = {
            node.id: build_node_view(
                node=node,
                graph=self._graph,
                result=self._evaluator.get_result(node.id),
                input_values=self._evaluator.collect_inputs(node),
                has_preview=self._scene.has_preview(node.id),
            ).model_dump(mode='json')
            for node in self._graph.nodes
        }
        self._update_document_state()
        if is_structure_changed and self._sync_canvas is not None:
            self._sync_canvas(self._graph.nodes, self._graph.wires, list(state.selected_ids))
        self._view.update()
        # The first geometry in an empty view can lie anywhere
        if is_fitted or (was_empty and not self._scene.is_empty):
            self._view.fit_view()
