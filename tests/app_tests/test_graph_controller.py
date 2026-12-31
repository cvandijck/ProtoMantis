"""Edits through the app's own controller, with everything but the browser."""

from pathlib import Path

import pytest
import yaml

from protomantis.app.app import App
from protomantis.app.controller.graph import GraphController
from protomantis.app.examples import EXAMPLES_FOLDER
from protomantis.app.scene import GraphScene
from protomantis.app.state import AppState
from protomantis.graph.document import GraphDocument
from protomantis.resources import get_resource_path
from protomantis.vtk.engine import RenderEngine

EXAMPLES = sorted(path.stem for path in get_resource_path(EXAMPLES_FOLDER).glob('*.yaml'))

# In one process: each app copies VTK's browser build into the same folder of trame-vtklocal
pytestmark = pytest.mark.xdist_group('app')


@pytest.fixture
def state(app: App) -> AppState:
    return app.state


@pytest.fixture
def controller(app: App) -> GraphController:
    controller = app.controller.graph
    controller.open_example('Twisted tower')
    controller.start_session(is_restorable=True)
    return controller


@pytest.mark.parametrize('name', EXAMPLES)
def test_example_runs_without_errors(app: App, controller: GraphController, name: str):
    controller.open_example(name)
    # Read as the browser does: the typed state only writes the nodes
    nodes = app.server.state[app.state.graph.name.nodes]
    assert app.state.graph.data.name == name
    assert {node['status'] for node in nodes.values()} == {'ok'}


def test_changed_value_runs_the_graph_and_undoes(controller: GraphController):
    before = controller.serialize_document()
    slider = next(n for n in controller.graph.nodes if n.component.id == 'inputs.integer_slider')
    for value in (10, 11, 12):
        controller.set_input(node_id=slider.id, input_name='value', value=value)
    assert controller.graph.get_node(slider.id).values['value'] == 12
    # A drag is one step
    controller.undo()
    assert controller.serialize_document() == before
    controller.redo()
    assert controller.graph.get_node(slider.id).values['value'] == 12


def test_moved_wire_undoes_in_one_step(controller: GraphController):
    before = yaml.safe_load(controller.serialize_document())
    # The resolution's slider goes to the number of sides, which had a slider of its own
    controller.move_wire(
        wire_id='n3.result->n6.Resolution',
        connection={
            'source': 'n3',
            'sourceHandle': 'result',
            'target': 'n2',
            'targetHandle': 'NumberOfSides',
        },
    )
    assert [wire.source for wire in controller.graph.list_wires_to('n2')] == ['n3']
    assert not any(w.target_port == 'Resolution' for w in controller.graph.wires)
    controller.undo()
    assert yaml.safe_load(controller.serialize_document()) == before


def test_wire_dropped_where_it_was_is_no_edit(controller: GraphController, state: AppState):
    controller.move_wire(
        wire_id='n3.result->n6.Resolution',
        connection={
            'source': 'n3',
            'sourceHandle': 'result',
            'target': 'n6',
            'targetHandle': 'Resolution',
        },
    )
    assert not state.graph.data.can_undo


def test_removed_node_comes_back_with_its_wires(controller: GraphController):
    before = yaml.safe_load(controller.serialize_document())
    controller.remove_items(node_ids=['n5'], wire_ids=[])
    assert len(yaml.safe_load(controller.serialize_document())['wires']) < len(before['wires'])
    controller.undo()
    assert yaml.safe_load(controller.serialize_document()) == before


@pytest.mark.parametrize('content', ['nodes: 3', 'nodes: [', ''])
def test_file_that_is_no_graph_leaves_the_open_graph(
    controller: GraphController, state: AppState, content: str
):
    before = controller.serialize_document()
    controller.open_document(content)
    assert controller.serialize_document() == before
    assert 'not a ProtoMantis graph' in state.graph.data.message


def test_graph_with_a_missing_component_opens(controller: GraphController, state: AppState):
    controller.open_document("""
nodes:
- {id: n1, component: user.my_parts.Gone, x: 0, y: 0, values: {size: 3}}
- {id: n2, component: vtk.vtkSphereSource, x: 0, y: 0}
""")
    assert len(controller.graph) == 2
    assert 'user.my_parts.Gone' in state.graph.data.message
    assert not state.graph.data.has_unsaved_changes


def test_saved_graph_opens_again(controller: GraphController, tmp_path: Path):
    path = tmp_path / 'graph.yaml'
    path.write_text(controller.serialize_document(), encoding='utf-8')
    controller.create_document()
    assert len(controller.graph) == 0
    controller.open_document(path.read_text(encoding='utf-8'))
    assert controller.serialize_document() == path.read_text(encoding='utf-8')


def test_kept_graph_comes_back_in_a_new_session(controller: GraphController, state: AppState):
    # Looking at the first graph keeps nothing, or it would replace the graph to restore
    assert state.graph.data.kept_document == ''
    controller.rename_document('Mine')
    controller.move_nodes({'n1': {'x': 1.0, 'y': 2.0}})
    kept_document = state.graph.data.kept_document
    before = controller.serialize_document()

    controller.open_example('Implicit surface')
    controller.start_session(is_restorable=True)
    assert controller.restore_document(kept_document)
    assert controller.serialize_document() == before
    assert not state.graph.data.can_undo


@pytest.mark.parametrize('is_restorable', [True, False], ids=['changed', 'opened from a file'])
def test_kept_graph_does_not_replace_a_graph_in_use(
    controller: GraphController, is_restorable: bool
):
    controller.start_session(is_restorable=is_restorable)
    if is_restorable:
        controller.toggle_preview('n1')
    before = controller.serialize_document()
    assert not controller.restore_document('{"name": "Kept"}')
    assert controller.serialize_document() == before


def test_saving_clears_the_unsaved_changes(controller: GraphController, state: AppState):
    assert not state.graph.data.has_unsaved_changes
    controller.toggle_preview('n1')
    assert state.graph.data.has_unsaved_changes
    controller.confirm_saved(
        file_id=state.graph.data.file_id, content=controller.serialize_document()
    )
    assert not state.graph.data.has_unsaved_changes
    controller.undo()
    assert state.graph.data.has_unsaved_changes


def test_undo_goes_back_to_the_file_of_the_graph_before(
    controller: GraphController, state: AppState
):
    """Or saving would write the graph before over the file of the one after."""
    file_id = state.graph.data.file_id
    controller.create_document()
    assert state.graph.data.file_id != file_id
    controller.undo()
    assert state.graph.data.file_id == file_id


@pytest.mark.parametrize('file_name', ['graph.yaml', 'graph.json'])
def test_graph_of_the_command_line_saves_to_its_path(
    controller: GraphController, state: AppState, tmp_path: Path, file_name: str
):
    path = tmp_path / file_name
    controller.open_document(content=controller.serialize_document(file_name), path=path)
    controller.rename_document('Renamed')
    controller.save_to_path()
    assert not state.graph.data.has_unsaved_changes
    content = path.read_text(encoding='utf-8')
    assert content.startswith('{') == (path.suffix == '.json')
    assert GraphDocument.from_yaml(content).name == 'Renamed'

    # Saved as another file: the path is no longer the graph's
    controller.confirm_saved(file_id=state.graph.data.file_id, content=content)
    controller.rename_document('Renamed again')
    controller.save_to_path()
    assert path.read_text(encoding='utf-8') == content


def test_moved_nodes_are_drawn_where_they_are_after_a_reload(app: App):
    """A page that loads draws what the canvas last got, not what the browser before it moved."""
    controller = GraphController(
        state=app.state,
        library=app.library,
        scene=GraphScene(RenderEngine()),
        view=app.controller.view,
    )
    drawn_positions = {}
    controller.register_canvas(
        lambda nodes, _wires, _selected_ids: drawn_positions.update(
            {node.id: (node.x, node.y) for node in nodes}
        )
    )
    controller.open_example('Twisted tower')
    controller.move_nodes({'n1': {'x': 1.0, 'y': 2.0}})
    assert drawn_positions['n1'] == (1.0, 2.0)


def test_unfolded_nodes_stay_so_until_another_graph_opens(
    controller: GraphController, state: AppState
):
    state.graph.data.unfolded_ids = ['n2']
    controller.toggle_preview('n2')
    controller.undo()
    assert state.graph.data.unfolded_ids == ['n2']
    # Its nodes have the same ids
    controller.open_example('Implicit surface')
    assert state.graph.data.unfolded_ids == []
