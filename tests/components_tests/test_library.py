from pathlib import Path

import numpy as np
import pytest
from vtkmodules.vtkCommonDataModel import vtkPolyData

from protomantis.components.library import ComponentLibrary, build_library
from protomantis.graph.evaluation import GraphEvaluator, NodeStatus
from protomantis.graph.graph import Graph

USER_COMPONENTS = '''
from dataclasses import dataclass
from typing import Annotated, NamedTuple

from protomantis.components.python_components import Limits, component


class Division(NamedTuple):
    quotient: int
    remainder: int


@component(name='Divide', category='Mine')
def divide(value: int, by: Annotated[int, Limits(1, 9)] = 2) -> Division:
    """Divide whole numbers."""
    return Division(*divmod(value, by))


@component()
@dataclass
class Box:
    width: float = 2.0
    height: float = 3.0

    def compute_area(self, scale: float = 1.0) -> float:
        return self.width * self.height * scale


def helper() -> int:
    return 1
'''


@pytest.fixture(scope='module')
def library(tmp_path_factory: pytest.TempPathFactory) -> ComponentLibrary:
    path: Path = tmp_path_factory.mktemp('components') / 'mine.py'
    path.write_text(USER_COMPONENTS)
    return build_library([path])


def test_user_function_gets_ports_from_its_signature(library: ComponentLibrary):
    divide = library.get_component('user.mine.divide')
    assert (divide.name, divide.category) == ('Divide', 'Mine')
    assert [port.is_required for port in divide.inputs] == [True, False]
    assert [port.name for port in divide.outputs] == ['quotient', 'remainder']
    assert divide.run({'value': 7, 'by': 2}) == (3, 1)


def test_user_class_gives_a_constructor_properties_and_methods(library: ComponentLibrary):
    ids = {entry.id for entry in library.entries if entry.id.startswith('user.mine.')}
    assert ids == {
        'user.mine.divide',
        'user.mine.Box',
        'user.mine.Box.properties',
        'user.mine.Box.compute_area',
    }
    graph = Graph()
    box = graph.add_node(library.get_component('user.mine.Box'))
    area = graph.add_node(library.get_component('user.mine.Box.compute_area'))
    instance_port = area.component.inputs[0].name
    graph.add_wire(source=box.id, source_port='result', target=area.id, target_port=instance_port)
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    assert evaluator.get_result(area.id).outputs['result'] == 6.0


def test_vtk_function_filter_and_numpy_range_work_together(library: ComponentLibrary):
    graph = Graph()
    plane = graph.add_node(library.get_component('vtk.vtkPlane'))
    sphere = graph.add_node(library.get_component('vtk.vtkSphereSource'))
    clip = graph.add_node(library.get_component('vtk.vtkClipPolyData'))
    radii = graph.add_node(library.get_component('numpy.linspace'))
    radii.values.update(start='1', stop='2', num=3)
    graph.add_wire(
        source=plane.id, source_port='function', target=clip.id, target_port='ClipFunction'
    )
    graph.add_wire(source=sphere.id, source_port='output', target=clip.id, target_port='input')
    graph.add_wire(source=radii.id, source_port='result', target=sphere.id, target_port='Radius')
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()

    halves = evaluator.get_result(clip.id).outputs['output']
    assert all(isinstance(half, vtkPolyData) for half in halves)
    # The plane keeps the upper half; bounds are (xmin, xmax, ymin, ymax, zmin, zmax)
    np.testing.assert_allclose([half.GetBounds()[4] for half in halves], 0.0, atol=1e-6)
    np.testing.assert_allclose([half.GetBounds()[5] for half in halves], [1.0, 1.5, 2.0])


def test_vtk_error_becomes_the_error_of_the_node(library: ComponentLibrary):
    graph = Graph()
    sphere = graph.add_node(library.get_component('vtk.vtkSphereSource'))
    clip = graph.add_node(library.get_component('vtk.vtkClipPolyData'))
    graph.add_wire(source=sphere.id, source_port='output', target=clip.id, target_port='input')
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    assert evaluator.get_result(clip.id).status is NodeStatus.ERROR
    assert 'clip' in evaluator.get_result(clip.id).message.lower()


def test_numpy_points_become_a_vtk_line_and_a_matrix_moves_it(library: ComponentLibrary):
    graph = Graph()
    columns = graph.add_node(library.get_component('numpy.column_stack'))
    for values in ('0, 1, 2', '0, 0, 0', '5, 6, 7'):
        column = graph.add_node(library.get_component('numpy.atleast_1d'))
        column.values['arys'] = values
        graph.add_wire(source=column.id, source_port='result', target=columns.id, target_port='tup')
    line = graph.add_node(library.get_component('vtk.vtkLineSource'))
    transform = graph.add_node(library.get_component('vtk.vtkTransform'))
    transform.values['Matrix'] = '1 0 0 10; 0 1 0 0; 0 0 1 0; 0 0 0 1'
    move = graph.add_node(library.get_component('vtk.vtkTransformFilter'))
    graph.add_wire(source=columns.id, source_port='result', target=line.id, target_port='Points')
    graph.add_wire(source=line.id, source_port='output', target=move.id, target_port='input')
    graph.add_wire(
        source=transform.id, source_port='function', target=move.id, target_port='Transform'
    )
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    moved = evaluator.get_result(move.id).outputs['output']
    np.testing.assert_allclose(moved.GetBounds(), (10, 12, 0, 0, 5, 7))


def test_transform_scales_then_turns_then_moves(library: ComponentLibrary):
    graph = Graph()
    line = graph.add_node(library.get_component('vtk.vtkLineSource'))
    line.values.update(Point1=[0.0, 0.0, 0.0], Point2=[1.0, 0.0, 0.0])
    transform = graph.add_node(library.get_component('vtk.vtkTransform'))
    transform.values.update(Translate=[10.0, 0.0, 0.0], RotateZ=90.0, Scale=[3.0, 1.0, 1.0])
    move = graph.add_node(library.get_component('vtk.vtkTransformFilter'))
    graph.add_wire(source=line.id, source_port='output', target=move.id, target_port='input')
    graph.add_wire(
        source=transform.id, source_port='function', target=move.id, target_port='Transform'
    )
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    moved = evaluator.get_result(move.id).outputs['output']
    np.testing.assert_allclose(moved.GetPoint(1), (10, 3, 0), atol=1e-6)


def test_untouched_transform_changes_nothing(library: ComponentLibrary):
    component = library.get_component('vtk.vtkTransform')
    defaults = {port.name: port.default for port in component.inputs}
    assert defaults['Scale'] == [1.0, 1.0, 1.0]
    assert defaults['Translate'] == [0.0, 0.0, 0.0]
    (transform,) = component.run({name: value for name, value in defaults.items() if value})
    assert transform.TransformPoint(1.0, 2.0, 3.0) == (1.0, 2.0, 3.0)


def test_long_list_of_settings_starts_with_the_main_ones(library: ComponentLibrary):
    sphere = library.get_component('vtk.vtkSphereSource')
    main = [port.name for port in sphere.inputs if not port.group]
    assert main == ['Radius', 'Center', 'ThetaResolution', 'PhiResolution']
    assert {port.group for port in sphere.inputs if not port.is_shown} == {'More'}


def test_settings_shared_by_a_kind_of_class_are_apart(library: ComponentLibrary):
    ellipsoid = library.get_component('vtk.vtkParametricEllipsoid')
    groups = {port.name: port.group for port in ellipsoid.inputs}
    assert groups['XRadius'] == ''
    assert groups['JoinU'] == 'From vtkParametricFunction'


def test_input_that_needs_a_wire_is_a_main_one(library: ComponentLibrary):
    glyph = library.get_component('vtk.vtkGlyph3D')
    assert glyph.get_input('SourceTransform').is_shown
    assert not glyph.get_input('FollowedCameraPosition').is_shown
