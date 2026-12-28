import numpy as np
from vtkmodules.vtkCommonDataModel import vtkPolyData
from vtkmodules.vtkFiltersCore import vtkAppendPolyData
from vtkmodules.vtkFiltersSources import vtkSphereSource

from protomantis.vtk.arrays import cells_from_arrays, points_from_array
from protomantis.vtk.preview import build_preview


def test_points_and_geometry_in_one_list_are_drawn_together():
    source = vtkSphereSource()
    source.Update()
    preview = build_preview([source.GetOutput(), np.zeros((4, 3))])
    assert preview is not None
    assert preview.GetNumberOfVerts() == 4
    assert preview.GetNumberOfPolys() == source.GetOutput().GetNumberOfPolys()


def test_numbers_have_no_preview():
    assert build_preview(3.0) is None
    assert build_preview(np.linspace(0.0, 1.0, 5)) is None


def test_browser_gets_cells_that_do_not_depend_on_the_platform():
    source = vtkSphereSource()
    append = vtkAppendPolyData()
    append.AddInputConnection(source.GetOutputPort())
    append.AddInputConnection(source.GetOutputPort())
    append.Update()
    cells = append.GetOutput().GetPolys()
    assert cells.GetConnectivityArray().GetClassName() == 'vtkIdTypeArray'

    preview = build_preview(append.GetOutput())
    assert preview is not None
    assert not preview.GetPolys().IsStorage64Bit()
    # The node's own geometry stays as it was
    assert cells.IsStorage64Bit()


def test_browser_can_read_cells_made_from_numpy():
    mesh = vtkPolyData()
    mesh.SetPoints(points_from_array(np.eye(3)))
    mesh.SetPolys(cells_from_arrays([np.array([[0, 1, 2]])]))
    preview = build_preview(mesh)
    assert preview is not None
    assert preview.GetPolys().GetConnectivityArray().GetDataTypeSize() == 4
