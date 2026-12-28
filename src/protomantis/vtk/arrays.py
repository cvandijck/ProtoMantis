"""NumPy arrays in and out of VTK, through the adaptors that VTK puts on its own classes.

Importing ``vtkmodules.util.data_model`` gives VTK's data objects a NumPy interface: ``points``,
``point_data['name']`` and constructors that take arrays. This adds the checks that they leave out.
"""

from typing import Any

import numpy as np
from vtkmodules.util import data_model
from vtkmodules.util.numpy_support import numpy_to_vtk
from vtkmodules.vtkCommonCore import vtkDataArray, vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkDataSet, vtkDataSetAttributes
from vtkmodules.vtkCommonMath import vtkMatrix4x4


def points_from_array(array: np.ndarray) -> vtkPoints:
    """VTK points from a row of coordinates per point."""
    return data_model.Points(data=np.asarray(array, dtype=float).reshape(-1, 3))


def points_to_array(points: vtkPoints) -> np.ndarray:
    return np.array(points.GetData()).reshape(-1, 3)


def cells_from_array(array: np.ndarray) -> vtkCellArray:
    """VTK cells from a row per cell, with the numbers of its points."""
    rows = np.atleast_2d(array).astype(np.int64)
    num_cells, cell_size = rows.shape
    return data_model.CellArray(
        offsets=np.arange(num_cells + 1) * cell_size, connectivity=rows.ravel()
    )


def cells_to_array(cells: vtkCellArray) -> np.ndarray | None:
    """A row per cell with the numbers of its points, or ``None`` if the cells differ in size."""
    cell_size = cells.IsHomogeneous()
    if cell_size <= 0:
        return None
    return np.array(cells.GetConnectivityArray()).reshape(-1, cell_size)


def matrix_from_array(array: np.ndarray) -> vtkMatrix4x4:
    matrix = vtkMatrix4x4()
    matrix.DeepCopy(np.asarray(array, dtype=float).reshape(16).tolist())
    return matrix


def data_array_from_array(array: np.ndarray) -> vtkDataArray:
    return numpy_to_vtk(np.ascontiguousarray(array), deep=True)


def data_array_to_array(data_array: vtkDataArray) -> np.ndarray:
    return np.array(data_array)


def get_named_array(attributes: Any, name: str) -> np.ndarray:
    """The array called ``name`` of ``dataset.point_data`` or ``dataset.cell_data``.

    Raises:
        ValueError: If there is no such array.
    """
    if name not in attributes:
        raise ValueError(f'There is no array {name!r}, only: {", ".join(attributes.keys()) or "-"}')
    return np.array(attributes[name])


def set_named_array(attributes: Any, name: str, values: np.ndarray, num_rows: int) -> None:
    """Add or replace an array of ``dataset.point_data`` or ``dataset.cell_data``.

    A new array becomes the active one, which VTK's filters use: as vectors if it has three
    columns, and as scalars otherwise.

    Raises:
        ValueError: If the values are not one, or one per row. VTK would repeat them to fit.
    """
    values = np.asarray(values)
    if values.dtype.kind == 'b':
        values = values.astype(np.uint8)
    if values.ndim == 0:
        values = np.full(num_rows, values)
    elif values.size == num_rows:
        # Such as the values of a volume, with an axis per direction
        values = values.ravel()
    if values.ndim > 2 or len(values) != num_rows:
        shape = ' × '.join(str(length) for length in values.shape)
        raise ValueError(f'{shape} values do not fit: {num_rows} are needed, or one for all')

    attributes[name] = values
    if attributes.IsArrayAnAttribute(attributes.keys().index(name)) == -1:
        is_vectors = values.shape[1:] == (3,)
        kind = vtkDataSetAttributes.VECTORS if is_vectors else vtkDataSetAttributes.SCALARS
        attributes.SetActiveAttribute(name, kind)


def validate_dataset(dataset: vtkDataSet, cell_arrays: list[vtkCellArray]) -> None:
    """Check that the parts of a dataset fit together, as VTK reads past the end if they don't.

    Raises:
        ValueError: If a cell uses a point that does not exist, or an array has too few values.
    """
    num_points = dataset.GetNumberOfPoints()
    for cells in cell_arrays:
        point_ids = np.asarray(cells.GetConnectivityArray())
        if point_ids.size and not 0 <= point_ids.min() <= point_ids.max() < num_points:
            raise ValueError(
                f'The cells use points {point_ids.min()} to {point_ids.max()},'
                f' and there are {num_points} points'
            )
    for attributes, num_rows, what in (
        (dataset.GetPointData(), num_points, 'points'),
        (dataset.GetCellData(), dataset.GetNumberOfCells(), 'cells'),
    ):
        for index in range(attributes.GetNumberOfArrays()):
            array = attributes.GetAbstractArray(index)
            if array.GetNumberOfTuples() != num_rows:
                raise ValueError(
                    f'The array {array.GetName()!r} has {array.GetNumberOfTuples()} values,'
                    f' and there are {num_rows} {what}'
                )
