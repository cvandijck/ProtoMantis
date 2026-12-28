import numpy as np
import pytest

from protomantis.components.library import ComponentLibrary, build_library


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
            'Polys': np.array([[0, 1, 2]]),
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
