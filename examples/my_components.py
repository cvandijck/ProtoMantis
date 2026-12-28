"""Your own building blocks: ``protomantis --components examples/my_components.py``."""

from dataclasses import dataclass
from typing import Annotated

import numpy as np
from vtkmodules.vtkCommonDataModel import vtkPolyData
from vtkmodules.vtkFiltersSources import vtkSphereSource

from protomantis.components.python_components import Limits, component


@component(category='My components', icon='mdi-flower-outline')
def sunflower_points(
    count: Annotated[int, Limits(1, 500)] = 200, spacing: Annotated[float, Limits(0.05, 1.0)] = 0.2
) -> np.ndarray:
    """Points spread as the seeds of a sunflower."""
    indices = np.arange(count)
    angles = indices * np.pi * (3.0 - np.sqrt(5.0))
    radii = spacing * np.sqrt(indices)
    return np.column_stack([radii * np.cos(angles), radii * np.sin(angles), np.zeros(count)])


@component(category='My components', icon='mdi-snowman')
@dataclass
class Snowman:
    """A class: one block builds it, others read its fields and call its methods."""

    radius: Annotated[float, Limits(0.1, 5.0)] = 1.0
    shrink: Annotated[float, Limits(0.3, 1.0)] = 0.7

    def build_balls(self, count: Annotated[int, Limits(1, 6)] = 3) -> list[vtkPolyData]:
        """The balls, from the bottom to the top."""
        balls = []
        radius, height = self.radius, 0.0
        for _ in range(count):
            source = vtkSphereSource(radius=radius, center=(0.0, 0.0, height))
            source.SetThetaResolution(32)
            source.SetPhiResolution(32)
            source.Update()
            balls.append(source.GetOutput())
            height += radius * (1.0 + self.shrink) * 0.9
            radius *= self.shrink
        return balls
