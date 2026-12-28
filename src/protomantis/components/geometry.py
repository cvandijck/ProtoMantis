"""Components that make, move, change and measure geometry.

Each is a plain function on VTK geometry and NumPy arrays, and an example of how to write one.
"""

from typing import Annotated, NamedTuple

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import (
    vtkCellArray,
    vtkImageData,
    vtkPlane,
    vtkPointSet,
    vtkPolyData,
)
from vtkmodules.vtkCommonTransforms import vtkTransform
from vtkmodules.vtkFiltersCore import (
    vtkAppendPolyData,
    vtkClipPolyData,
    vtkContourFilter,
    vtkMassProperties,
    vtkPolyDataNormals,
    vtkTriangleFilter,
    vtkTubeFilter,
    vtkWindowedSincPolyDataFilter,
)
from vtkmodules.vtkFiltersGeneral import vtkBooleanOperationPolyDataFilter, vtkTransformFilter
from vtkmodules.vtkFiltersModeling import (
    vtkLinearExtrusionFilter,
    vtkLinearSubdivisionFilter,
    vtkLoopSubdivisionFilter,
)
from vtkmodules.vtkFiltersSources import (
    vtkConeSource,
    vtkCubeSource,
    vtkCylinderSource,
    vtkRegularPolygonSource,
    vtkSphereSource,
)

from protomantis.components.python_components import Limits, component
from protomantis.vtk.errors import catch_vtk_errors

SHAPES = 'Shapes'
TRANSFORM = 'Transform'
MODIFY = 'Modify'
MEASURE = 'Measure'

ORIGIN = (0.0, 0.0, 0.0)
Z_AXIS = (0.0, 0.0, 1.0)


# ── Shapes ────────────────────────────────────────────────────────────────────────────────────


@component(category=SHAPES, icon='mdi-circle')
def sphere(
    radius: Annotated[float, Limits(0, 10)] = 1.0,
    center: tuple[float, float, float] = ORIGIN,
    resolution: Annotated[int, Limits(3, 100)] = 32,
) -> vtkPolyData:
    """A sphere."""
    source = vtkSphereSource()
    source.SetRadius(radius)
    source.SetCenter(*center)
    source.SetThetaResolution(resolution)
    source.SetPhiResolution(resolution)
    source.Update()
    return source.GetOutput()


@component(category=SHAPES, icon='mdi-cube')
def box(
    width: Annotated[float, Limits(0, 10)] = 1.0,
    depth: Annotated[float, Limits(0, 10)] = 1.0,
    height: Annotated[float, Limits(0, 10)] = 1.0,
    center: tuple[float, float, float] = ORIGIN,
) -> vtkPolyData:
    """A box along the axes."""
    source = vtkCubeSource()
    source.SetXLength(width)
    source.SetYLength(depth)
    source.SetZLength(height)
    source.SetCenter(*center)
    source.Update()
    return source.GetOutput()


@component(category=SHAPES, icon='mdi-cylinder')
def cylinder(
    radius: Annotated[float, Limits(0, 10)] = 0.5,
    height: Annotated[float, Limits(0, 10)] = 2.0,
    resolution: Annotated[int, Limits(3, 100)] = 32,
) -> vtkPolyData:
    """A cylinder along the Z axis, around the origin."""
    source = vtkCylinderSource()
    source.SetRadius(radius)
    source.SetHeight(height)
    source.SetResolution(resolution)
    source.Update()
    return rotate(source.GetOutput(), angle=90.0, axis=(1.0, 0.0, 0.0))


@component(category=SHAPES, icon='mdi-cone')
def cone(
    radius: Annotated[float, Limits(0, 10)] = 0.5,
    height: Annotated[float, Limits(0, 10)] = 1.0,
    resolution: Annotated[int, Limits(3, 100)] = 32,
) -> vtkPolyData:
    """A cone that points along the Z axis, around the origin."""
    source = vtkConeSource()
    source.SetRadius(radius)
    source.SetHeight(height)
    source.SetResolution(resolution)
    source.SetDirection(*Z_AXIS)
    source.Update()
    return source.GetOutput()


@component(category=SHAPES, icon='mdi-hexagon-outline')
def polygon(
    sides: Annotated[int, Limits(3, 64)] = 6,
    radius: Annotated[float, Limits(0, 10)] = 1.0,
    center: tuple[float, float, float] = ORIGIN,
) -> vtkPolyData:
    """A flat regular polygon in the XY plane."""
    source = vtkRegularPolygonSource()
    source.SetNumberOfSides(sides)
    source.GeneratePolylineOff()
    source.SetRadius(radius)
    source.SetCenter(*center)
    source.Update()
    return source.GetOutput()


@component(category=SHAPES, icon='mdi-vector-polyline')
def polyline(points: np.ndarray, closed: bool = False) -> vtkPolyData:
    """A line through points, in their order."""
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    ids = [*range(len(points)), 0] if closed else range(len(points))
    lines = vtkCellArray()
    lines.InsertNextCell(len(ids))
    for point_id in ids:
        lines.InsertCellPoint(point_id)
    line = vtkPolyData()
    line.SetPoints(_build_points(points))
    line.SetLines(lines)
    return line


@component(category=SHAPES, icon='mdi-waves')
def gyroid(
    size: Annotated[float, Limits(0.1, 10)] = 2.0,
    cells: Annotated[float, Limits(0.5, 6)] = 2.0,
    level: Annotated[float, Limits(-1.4, 1.4)] = 0.0,
    resolution: Annotated[int, Limits(10, 100)] = 50,
) -> vtkPolyData:
    """A gyroid: a surface that repeats in every direction, sampled with NumPy."""
    phase = np.linspace(-np.pi * cells, np.pi * cells, resolution)
    # VTK counts along X first, so X is the last axis of the array
    z, y, x = np.meshgrid(phase, phase, phase, indexing='ij')
    values = np.sin(x) * np.cos(y) + np.sin(y) * np.cos(z) + np.sin(z) * np.cos(x)

    image = vtkImageData()
    image.SetDimensions(resolution, resolution, resolution)
    image.SetSpacing(*[size / (resolution - 1)] * 3)
    image.SetOrigin(*[-size / 2] * 3)
    image.GetPointData().SetScalars(numpy_to_vtk(values.ravel(), deep=True))
    contour = vtkContourFilter()
    contour.SetInputData(image)
    contour.SetValue(0, level)
    contour.Update()
    surface = contour.GetOutput()
    # The level as a value per point would only color the surface evenly
    surface.GetPointData().SetScalars(None)
    return surface


# ── Transform ─────────────────────────────────────────────────────────────────────────────────


@component(category=TRANSFORM, icon='mdi-cursor-move')
def move(geometry: vtkPolyData, translation: tuple[float, float, float] = Z_AXIS) -> vtkPolyData:
    """Move geometry along a vector."""
    transform = vtkTransform()
    transform.Translate(*translation)
    return _apply_transform(geometry, transform)


@component(category=TRANSFORM, icon='mdi-rotate-orbit')
def rotate(
    geometry: vtkPolyData,
    angle: Annotated[float, Limits(-360, 360)] = 45.0,
    axis: tuple[float, float, float] = Z_AXIS,
    center: tuple[float, float, float] = ORIGIN,
) -> vtkPolyData:
    """Turn geometry around an axis through a point, by an angle in degrees."""
    if not np.any(axis):
        raise ValueError('The axis has no direction: it is 0, 0, 0')
    transform = vtkTransform()
    transform.Translate(*center)
    transform.RotateWXYZ(angle, *axis)
    transform.Translate(*(-np.asarray(center)))
    return _apply_transform(geometry, transform)


@component(category=TRANSFORM, icon='mdi-resize')
def scale(
    geometry: vtkPolyData,
    factor: Annotated[float, Limits(0, 10)] = 2.0,
    center: tuple[float, float, float] = ORIGIN,
) -> vtkPolyData:
    """Make geometry larger or smaller around a point."""
    transform = vtkTransform()
    transform.Translate(*center)
    transform.Scale(factor, factor, factor)
    transform.Translate(*(-np.asarray(center)))
    return _apply_transform(geometry, transform)


@component(category=TRANSFORM, icon='mdi-content-copy')
def copy_to_points(geometry: vtkPolyData, points: np.ndarray) -> vtkPolyData:
    """A copy of geometry at each point, merged into one."""
    offsets = np.asarray(points, dtype=float).reshape(-1, 3)
    return merge([move(geometry, translation=tuple(offset)) for offset in offsets])


@component(category=TRANSFORM, icon='mdi-rotate-3d-variant')
def polar_array(
    geometry: vtkPolyData,
    count: Annotated[int, Limits(1, 100)] = 6,
    angle: Annotated[float, Limits(0, 360)] = 360.0,
    axis: tuple[float, float, float] = Z_AXIS,
) -> vtkPolyData:
    """Copies of geometry turned around an axis, merged into one."""
    # A full turn ends where it starts, so its last copy would lie on the first
    angles = np.linspace(0, angle, count, endpoint=angle % 360 != 0)
    return merge([rotate(geometry, angle=float(turn), axis=axis) for turn in angles])


# ── Modify ────────────────────────────────────────────────────────────────────────────────────


@component(category=MODIFY, icon='mdi-set-merge')
def merge(geometries: list[vtkPolyData]) -> vtkPolyData:
    """Put geometry together as one, without joining the surfaces. Takes any number of wires."""
    append = vtkAppendPolyData()
    for geometry in geometries:
        append.AddInputData(geometry)
    append.Update()
    return append.GetOutput()


@component(category=MODIFY, icon='mdi-screw-lag')
def twist(geometry: vtkPolyData, angle: Annotated[float, Limits(-720, 720)] = 90.0) -> vtkPolyData:
    """Turn geometry around the Z axis, from nothing at the bottom to the angle at the top."""
    points = _read_points(geometry)
    angles = np.radians(angle) * _compute_height_fractions(points)
    cosines, sines = np.cos(angles), np.sin(angles)
    twisted = points.copy()
    twisted[:, 0] = cosines * points[:, 0] - sines * points[:, 1]
    twisted[:, 1] = sines * points[:, 0] + cosines * points[:, 1]
    return _replace_points(geometry, twisted)


@component(category=MODIFY, icon='mdi-triangle-outline')
def taper(geometry: vtkPolyData, factor: Annotated[float, Limits(0, 3)] = 0.5) -> vtkPolyData:
    """Scale geometry around the Z axis, from its own size at the bottom to a factor at the top."""
    points = _read_points(geometry)
    factors = 1 + (factor - 1) * _compute_height_fractions(points)
    tapered = points.copy()
    tapered[:, :2] *= factors[:, None]
    return _replace_points(geometry, tapered)


@component(category=MODIFY, icon='mdi-access-point')
def ripple(
    geometry: vtkPolyData,
    amplitude: Annotated[float, Limits(0, 1)] = 0.1,
    frequency: Annotated[float, Limits(0, 20)] = 4.0,
    phase: Annotated[float, Limits(0, 6.28)] = 0.0,
) -> vtkPolyData:
    """Push a surface in and out along its normals, in waves over its height."""
    normals_filter = vtkPolyDataNormals()
    normals_filter.SetInputData(geometry)
    normals_filter.SplittingOff()
    normals_filter.Update()
    surface = normals_filter.GetOutput()
    points = _read_points(surface)
    normals = vtk_to_numpy(surface.GetPointData().GetNormals())
    waves = amplitude * np.sin(frequency * points[:, 2] + phase)
    return _replace_points(surface, points + waves[:, None] * normals)


@component(category=MODIFY, icon='mdi-pipe')
def tube(
    lines: vtkPolyData,
    radius: Annotated[float, Limits(0, 2)] = 0.1,
    sides: Annotated[int, Limits(3, 64)] = 12,
) -> vtkPolyData:
    """A round tube along lines."""
    tube_filter = vtkTubeFilter()
    tube_filter.SetInputData(lines)
    tube_filter.SetRadius(radius)
    tube_filter.SetNumberOfSides(sides)
    tube_filter.CappingOn()
    tube_filter.Update()
    return tube_filter.GetOutput()


@component(category=MODIFY, icon='mdi-arrow-expand-up')
def extrude(
    geometry: vtkPolyData, direction: tuple[float, float, float] = Z_AXIS, capped: bool = True
) -> vtkPolyData:
    """Pull a flat shape or a line along a vector."""
    extrusion = vtkLinearExtrusionFilter()
    extrusion.SetInputData(geometry)
    extrusion.SetExtrusionTypeToVectorExtrusion()
    extrusion.SetVector(*direction)
    extrusion.SetCapping(capped)
    extrusion.Update()
    return extrusion.GetOutput()


@component(category=MODIFY, icon='mdi-content-cut')
def cut_with_plane(
    geometry: vtkPolyData,
    origin: tuple[float, float, float] = ORIGIN,
    normal: tuple[float, float, float] = Z_AXIS,
) -> vtkPolyData:
    """Keep the part of geometry on the side of a plane that its normal points to."""
    plane = vtkPlane()
    plane.SetOrigin(*origin)
    plane.SetNormal(*normal)
    clip = vtkClipPolyData()
    clip.SetInputData(geometry)
    clip.SetClipFunction(plane)
    clip.Update()
    return clip.GetOutput()


@component(category=MODIFY, icon='mdi-grid')
def subdivide(
    geometry: vtkPolyData,
    steps: Annotated[int, Limits(0, 5)] = 1,
    smooth: bool = False,
) -> vtkPolyData:
    """Split each triangle in four, per step; smooth also rounds the shape."""
    if steps == 0:
        return geometry
    subdivision = vtkLoopSubdivisionFilter() if smooth else vtkLinearSubdivisionFilter()
    subdivision.SetInputData(_triangulate(geometry))
    subdivision.SetNumberOfSubdivisions(steps)
    with catch_vtk_errors(subdivision):
        subdivision.Update()
    return subdivision.GetOutput()


@component(category=MODIFY, icon='mdi-blur')
def smooth(geometry: vtkPolyData, iterations: Annotated[int, Limits(0, 100)] = 20) -> vtkPolyData:
    """Even out a surface, keeping about its volume."""
    smoothing = vtkWindowedSincPolyDataFilter()
    smoothing.SetInputData(_triangulate(geometry))
    smoothing.SetNumberOfIterations(iterations)
    smoothing.SetPassBand(0.05)
    smoothing.Update()
    return smoothing.GetOutput()


@component(category=MODIFY, icon='mdi-vector-union')
def union(first: vtkPolyData, second: vtkPolyData) -> vtkPolyData:
    """The outside of two closed surfaces that cross."""
    return _combine_surfaces(first, second, operation='Union')


@component(category=MODIFY, icon='mdi-vector-difference')
def difference(first: vtkPolyData, second: vtkPolyData) -> vtkPolyData:
    """The first closed surface with the second cut out of it."""
    return _combine_surfaces(first, second, operation='Difference')


@component(category=MODIFY, icon='mdi-vector-intersection')
def intersection(first: vtkPolyData, second: vtkPolyData) -> vtkPolyData:
    """What two closed surfaces have in common."""
    return _combine_surfaces(first, second, operation='Intersection')


# ── Measure ───────────────────────────────────────────────────────────────────────────────────


class Size(NamedTuple):
    area: float
    volume: float


class Bounds(NamedTuple):
    minimum: tuple[float, float, float]
    maximum: tuple[float, float, float]
    center: tuple[float, float, float]


@component(category=MEASURE, icon='mdi-ruler-square')
def area_and_volume(geometry: vtkPolyData) -> Size:
    """The area of a surface, and the volume inside it if it is closed."""
    properties = vtkMassProperties()
    properties.SetInputData(_triangulate(geometry))
    properties.Update()
    return Size(area=properties.GetSurfaceArea(), volume=properties.GetVolume())


@component(category=MEASURE, icon='mdi-border-outside')
def bounds(geometry: vtkPointSet) -> Bounds:
    """The corners and the center of the box around geometry."""
    x_min, x_max, y_min, y_max, z_min, z_max = geometry.GetBounds()
    return Bounds(
        minimum=(x_min, y_min, z_min),
        maximum=(x_max, y_max, z_max),
        center=geometry.GetCenter(),
    )


@component(category=MEASURE, icon='mdi-dots-hexagon')
def points_of_geometry(geometry: vtkPointSet) -> np.ndarray:
    """The points of geometry as an array, with a row per point."""
    return _read_points(geometry)


def _build_points(points: np.ndarray) -> vtkPoints:
    vtk_points = vtkPoints()
    vtk_points.SetData(numpy_to_vtk(np.ascontiguousarray(points), deep=True))
    return vtk_points


def _read_points(geometry: vtkPointSet) -> np.ndarray:
    if geometry.GetNumberOfPoints() == 0:
        return np.empty((0, 3))
    return vtk_to_numpy(geometry.GetPoints().GetData()).astype(float)


def _replace_points(geometry: vtkPolyData, points: np.ndarray) -> vtkPolyData:
    """The same faces and lines with other points; the normals of the old ones are left out."""
    moved = vtkPolyData()
    moved.ShallowCopy(geometry)
    moved.SetPoints(_build_points(points))
    moved.GetPointData().SetNormals(None)
    moved.GetCellData().SetNormals(None)
    return moved


def _compute_height_fractions(points: np.ndarray) -> np.ndarray:
    """How high each point is, from 0 at the bottom to 1 at the top."""
    if len(points) == 0:
        return np.empty(0)
    heights = points[:, 2] - points[:, 2].min()
    return heights / max(heights.max(), np.finfo(float).tiny)


def _apply_transform(geometry: vtkPolyData, transform: vtkTransform) -> vtkPolyData:
    transform_filter = vtkTransformFilter()
    transform_filter.SetInputData(geometry)
    transform_filter.SetTransform(transform)
    transform_filter.Update()
    return transform_filter.GetPolyDataOutput()


def _triangulate(geometry: vtkPolyData) -> vtkPolyData:
    triangles = vtkTriangleFilter()
    triangles.SetInputData(geometry)
    triangles.PassLinesOff()
    triangles.PassVertsOff()
    triangles.Update()
    return triangles.GetOutput()


def _combine_surfaces(first: vtkPolyData, second: vtkPolyData, operation: str) -> vtkPolyData:
    boolean = vtkBooleanOperationPolyDataFilter()
    getattr(boolean, f'SetOperationTo{operation}')()
    boolean.SetInputData(0, _triangulate(first))
    boolean.SetInputData(1, _triangulate(second))
    with catch_vtk_errors(boolean):
        boolean.Update()
    return boolean.GetOutput()
