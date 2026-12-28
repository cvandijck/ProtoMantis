import numpy as np
import pytest

from protomantis.components.library import ComponentLibrary, build_library
from protomantis.graph.evaluation import GraphEvaluator
from protomantis.graph.graph import Graph


@pytest.fixture(scope='module')
def library() -> ComponentLibrary:
    return build_library()


def test_changed_points_leave_the_input_as_it_was(library: ComponentLibrary):
    (cube,) = library.get_component('vtk.vtkCubeSource').run({})
    open_polydata = library.get_component('vtk.vtkPolyData')
    names = [port.name for port in open_polydata.outputs]
    points = dict(zip(names, open_polydata.run({'input': cube}), strict=True))['Points']
    points[:, 2] *= 3
    stretched, *_ = open_polydata.run({'input': cube, 'Points': points})
    assert stretched.GetBounds()[4:] == (-1.5, 1.5)
    assert cube.GetBounds()[4:] == (-0.5, 0.5)
    assert stretched.GetNumberOfPolys() == 6


def test_mesh_is_built_from_arrays_alone(library: ComponentLibrary):
    mesh, *_ = library.get_component('vtk.vtkPolyData').run(
        {
            'Points': np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]]),
            'Polys': [np.array([[0, 1, 2]])],
        }
    )
    assert mesh.GetCell(0).ComputeArea() == 0.5


def test_numpy_volume_is_contoured_by_vtk(library: ComponentLibrary):
    axis = np.linspace(-1.0, 1.0, 21)
    z, y, x = np.meshgrid(axis, axis, axis, indexing='ij')
    image, *_ = library.get_component('vtk.vtkImageData').run(
        {'Dimensions': (21.0, 21.0, 21.0), 'Origin': (-1.0,) * 3, 'Spacing': (0.1,) * 3}
    )
    field, _ = library.get_component('vtk.vtkPointData').run(
        {'input': image, 'name': 'distance', 'values': np.sqrt(x**2 + y**2 + z**2)}
    )
    (surface,) = library.get_component('vtk.vtkContourFilter').run(
        {'input': field, 'ContourValues': np.array([0.5])}
    )[:1]
    np.testing.assert_allclose(surface.GetBounds(), [-0.5, 0.5] * 3, atol=1e-6)


def test_missing_array_names_those_there_are(library: ComponentLibrary):
    (cube,) = library.get_component('vtk.vtkCubeSource').run({})
    with pytest.raises(ValueError, match='only: Normals, TCoords'):
        library.get_component('vtk.vtkPointData').run({'input': cube, 'name': 'height'})


def test_mixed_polygons_go_through_numpy_and_keep_their_data(library: ComponentLibrary):
    # A cylinder has quads around it and a hexagon at each end
    graph = Graph()
    for component_id in (
        'vtk.vtkCylinderSource', 'vtk.vtkCellData', 'vtk.vtkPolyData', 'numpy.fliplr',
        'vtk.vtkPolyData',
    ):  # fmt: skip
        graph.add_node(library.get_component(component_id))
    graph.get_node('n2').values = {'name': 'face', 'values': '0 1 2 3 4 5 6 7'}
    source_port = graph.get_node('n1').component.outputs[0].name
    graph.add_wire(source='n1', source_port=source_port, target='n2', target_port='input')
    graph.add_wire(source='n2', source_port='output', target='n3', target_port='input')
    graph.add_wire(source='n3', source_port='Polys', target='n4', target_port='m')
    graph.add_wire(source='n3', source_port='output', target='n5', target_port='input')
    graph.add_wire(source='n4', source_port='result', target='n5', target_port='Polys')
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()

    assert [array.shape for array in evaluator.get_result('n3').outputs['Polys']] == [
        (6, 4),
        (2, 6),
    ]
    before = evaluator.get_result('n3').outputs['output']
    after = evaluator.get_result('n5').outputs['output']
    np.testing.assert_array_equal(after.cell_data['face'], np.arange(8))
    for index in range(8):
        ids_before, ids_after = (mesh.GetCell(index).GetPointIds() for mesh in (before, after))
        count = ids_before.GetNumberOfIds()
        assert [ids_after.GetId(i) for i in range(count)] == [
            ids_before.GetId(i) for i in reversed(range(count))
        ]


def test_several_meshes_keep_their_own_polygons(library: ComponentLibrary):
    graph = Graph()
    for component_id in ('vtk.vtkCylinderSource', 'vtk.vtkPolyData', 'vtk.vtkPolyData'):
        graph.add_node(library.get_component(component_id))
    graph.get_node('n1').values = {'Resolution': [3, 6]}
    source_port = graph.get_node('n1').component.outputs[0].name
    graph.add_wire(source='n1', source_port=source_port, target='n2', target_port='input')
    graph.add_wire(source='n2', source_port='Points', target='n3', target_port='Points')
    graph.add_wire(source='n2', source_port='Polys', target='n3', target_port='Polys')
    evaluator = GraphEvaluator(graph)
    evaluator.evaluate()
    meshes = evaluator.get_result('n3').outputs['output']
    assert [mesh.GetNumberOfPolys() for mesh in meshes] == [5, 8]
