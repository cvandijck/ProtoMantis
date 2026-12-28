"""NumPy arrays in and out of VTK, through the adaptors that VTK puts on its own classes.

Importing ``vtkmodules.util.data_model`` gives VTK's data objects a NumPy interface: ``points``,
``point_data['name']`` and constructors that take arrays. This adds the checks that they leave out.
"""

from itertools import pairwise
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


def cells_from_arrays(arrays: list[np.ndarray]) -> vtkCellArray:
    """VTK cells from arrays with a row per cell, holding the numbers of its points.

    Cells of different sizes go in separate arrays; the cells keep the order of the arrays.

    Raises:
        ValueError: If an array has more than two dimensions.
    """
    sizes = [np.empty(0, dtype=np.int64)]
    point_ids = [np.empty(0, dtype=np.int64)]
    for array in arrays:
        if array.ndim < 2 and array.size == 0:
            continue
        rows = np.atleast_2d(array).astype(np.int64)
        if rows.ndim > 2:
            raise ValueError(f'Cells are a row per cell, not {rows.ndim} dimensions')
        num_cells, cell_size = rows.shape
        sizes.append(np.full(num_cells, cell_size))
        point_ids.append(rows.ravel())
    offsets = np.concatenate([[0], np.cumsum(np.concatenate(sizes))]).astype(np.int64)
    return data_model.CellArray(offsets=offsets, connectivity=np.concatenate(point_ids))


def cells_to_arrays(cells: vtkCellArray) -> list[np.ndarray]:
    """An array per run of cells of the same size, with a row per cell.

    Only neighbours are put together, so the cells keep their order, on which their data relies.
    """
    offsets = np.array(cells.GetOffsetsArray())
    if len(offsets) < 2:
        return []
    point_ids = np.array(cells.GetConnectivityArray())
    sizes = np.diff(offsets)
    starts = [0, *(np.flatnonzero(np.diff(sizes)) + 1).tolist(), len(sizes)]
    return [
        point_ids[offsets[start] : offsets[stop]].reshape(stop - start, sizes[start])
        for start, stop in pairwise(starts)
    ]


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
