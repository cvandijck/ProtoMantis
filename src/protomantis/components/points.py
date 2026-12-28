"""Components that make points, as arrays with a row per point."""

from typing import Annotated, NamedTuple

import numpy as np

from protomantis.components.python_components import Limits, component

CATEGORY = 'Points'


class Coordinates(NamedTuple):
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray


@component(category=CATEGORY, icon='mdi-dots-triangle')
def construct_points(
    x: np.ndarray | float = 0.0, y: np.ndarray | float = 0.0, z: np.ndarray | float = 0.0
) -> np.ndarray:
    """Points from their coordinates; a single number serves every point."""
    columns = np.broadcast_arrays(*(np.atleast_1d(column) for column in (x, y, z)))
    return np.column_stack(columns).astype(float)


@component(category=CATEGORY, icon='mdi-call-split')
def deconstruct_points(points: np.ndarray) -> Coordinates:
    """The coordinates of points."""
    return Coordinates(*np.asarray(points, dtype=float).reshape(-1, 3).T)


@component(category=CATEGORY, icon='mdi-circle-outline')
def circle_points(
    radius: Annotated[float, Limits(0, 10)] = 1.0,
    count: Annotated[int, Limits(3, 200)] = 12,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> np.ndarray:
    """Points spread evenly on a circle in the XY plane."""
    angles = np.linspace(0, 2 * np.pi, count, endpoint=False)
    circle = np.column_stack([np.cos(angles), np.sin(angles), np.zeros(count)])
    return np.asarray(center) + radius * circle


@component(category=CATEGORY, icon='mdi-sine-wave')
def helix_points(
    radius: Annotated[float, Limits(0, 10)] = 1.0,
    height: Annotated[float, Limits(0, 20)] = 4.0,
    turns: Annotated[float, Limits(0, 20)] = 3.0,
    count: Annotated[int, Limits(2, 1000)] = 100,
) -> np.ndarray:
    """Points on a helix around the Z axis."""
    fractions = np.linspace(0, 1, count)
    angles = 2 * np.pi * turns * fractions
    return np.column_stack([radius * np.cos(angles), radius * np.sin(angles), height * fractions])


@component(category=CATEGORY, icon='mdi-dots-grid')
def grid_points(
    columns: Annotated[int, Limits(1, 50)] = 5,
    rows: Annotated[int, Limits(1, 50)] = 5,
    spacing: Annotated[float, Limits(0, 10)] = 1.0,
) -> np.ndarray:
    """Points on a grid in the XY plane, around the origin."""
    x, y = np.meshgrid(np.arange(columns), np.arange(rows), indexing='xy')
    x = (x.ravel() - (columns - 1) / 2) * spacing
    y = (y.ravel() - (rows - 1) / 2) * spacing
    return np.column_stack([x, y, np.zeros(x.size)])
