import numpy as np
import pytest
from vtkmodules.util.data_model import ImageData, PolyData
from vtkmodules.vtkCommonDataModel import vtkPolyData
from vtkmodules.vtkFiltersSources import vtkCubeSource

from protomantis.vtk.arrays import (
    cells_from_array,
    cells_to_array,
    points_from_array,
    points_to_array,
    set_named_array,
    validate_dataset,
)


@pytest.fixture
def cube() -> vtkPolyData:
    source = vtkCubeSource()
    source.Update()
    return source.GetOutput()


def test_points_and_cells_survive_the_round_trip():
    points = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    triangles = np.array([[0, 1, 2], [0, 1, 3]])
    np.testing.assert_array_equal(points_to_array(points_from_array(points)), points)
    np.testing.assert_array_equal(cells_to_array(cells_from_array(triangles)), triangles)


def test_cells_of_different_sizes_give_no_array(cube: vtkPolyData):
    cube.GetPolys().InsertNextCell(3, [0, 1, 2])
    assert cells_to_array(cube.GetPolys()) is None


def test_values_that_do_not_fit_are_refused(cube: PolyData):
    with pytest.raises(ValueError, match='7 values do not fit: 24'):
        set_named_array(
            attributes=cube.point_data, name='height', values=np.arange(7.0), num_rows=24
        )


def test_volume_and_single_value_fill_every_point():
    image = ImageData()
    image.SetDimensions(2, 3, 4)
    volume = np.arange(24.0).reshape(4, 3, 2)
    set_named_array(attributes=image.point_data, name='field', values=volume, num_rows=24)
    set_named_array(attributes=image.point_data, name='one', values=np.array(1), num_rows=24)
    # VTK counts along X first, so X is the last axis
    assert image.GetPointData().GetArray('field').GetValue(1) == volume[0, 0, 1]
    assert image.GetPointData().GetArray('one').GetNumberOfTuples() == 24


def test_cell_on_a_missing_point_is_refused(cube: vtkPolyData):
    with pytest.raises(ValueError, match='points 0 to 99'):
        validate_dataset(cube, [cells_from_array(np.array([[0, 1, 99]]))])
