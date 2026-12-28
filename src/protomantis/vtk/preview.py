"""Turning what a node gives into something the 3D view can draw."""

from typing import Any

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkDataSet, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkAppendPolyData, vtkPolyDataNormals
from vtkmodules.vtkFiltersGeneral import vtkVertexGlyphFilter
from vtkmodules.vtkFiltersGeometry import vtkGeometryFilter

# Edges sharper than this stay sharp; the faces around the others are shaded as one.
FEATURE_ANGLE = 30.0


def build_preview(value: Any) -> vtkPolyData | None:
    """The surface, lines and points to draw for ``value``, or ``None`` if it has none.

    Draws geometry, points as an array with a row per point, and lists of these.
    """
    parts = value if isinstance(value, list) else [value]
    previews = [preview for part in parts if (preview := _build_part_preview(part)) is not None]
    if not previews:
        return None
    if len(previews) == 1:
        merged = previews[0]
    else:
        append = vtkAppendPolyData()
        for preview in previews:
            append.AddInputData(preview)
        append.Update()
        merged = append.GetOutput()
    return _copy_with_compact_cells(_compute_normals(merged))


def _build_part_preview(part: Any) -> vtkPolyData | None:
    if isinstance(part, tuple) and len(part) == 3:
        part = np.array([part], dtype=float)
    if isinstance(part, np.ndarray):
        is_points = part.ndim == 2 and part.shape[1] == 3 and part.dtype.kind in 'iuf'
        return _build_vertices(part) if is_points and len(part) else None
    if not isinstance(part, vtkDataSet) or part.GetNumberOfPoints() == 0:
        return None

    preview = vtkPolyData()
    if isinstance(part, vtkPolyData):
        if part.GetNumberOfCells() == 0:
            return None
        preview.CopyStructure(part)
        return preview
    surface_filter = vtkGeometryFilter()
    surface_filter.SetInputData(part)
    surface_filter.Update()
    preview.CopyStructure(surface_filter.GetOutput())
    return preview


def _build_vertices(points: np.ndarray) -> vtkPolyData:
    vtk_points = vtkPoints()
    vtk_points.SetData(numpy_to_vtk(np.ascontiguousarray(points, dtype=float), deep=True))
    data = vtkPolyData()
    data.SetPoints(vtk_points)
    glyphs = vtkVertexGlyphFilter()
    glyphs.SetInputData(data)
    glyphs.Update()
    return glyphs.GetOutput()


def _compute_normals(preview: vtkPolyData) -> vtkPolyData:
    if preview.GetNumberOfPolys() + preview.GetNumberOfStrips() == 0:
        return preview
    normals = vtkPolyDataNormals()
    normals.SetInputData(preview)
    normals.SetFeatureAngle(FEATURE_ANGLE)
    # As the faces are: a clipped or open surface has no outside to turn them to
    normals.ConsistencyOff()
    normals.Update()
    return normals.GetOutput()


def _copy_with_compact_cells(preview: vtkPolyData) -> vtkPolyData:
    """Copy geometry with cells that the browser reads as they are.

    Many filters keep their cells in arrays of ``vtkIdType``, and NumPy gives ``long``. Both have 64
    bits here and 32 in the browser, where such cells come out scrambled. The cells are copied, as
    nodes share them.
    """
    compact = vtkPolyData()
    compact.ShallowCopy(preview)
    for name in ('Verts', 'Lines', 'Polys', 'Strips'):
        cells = vtkCellArray()
        # ConvertToSmallestStorage would skip cells made from NumPy arrays
        cells.Use32BitStorage()
        cells.Append(getattr(preview, f'Get{name}')())
        getattr(compact, f'Set{name}')(cells)
    return compact
