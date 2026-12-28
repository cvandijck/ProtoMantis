"""Components that start a graph with a value, and the panel that shows one."""

from typing import Annotated, Any

import numpy as np

from protomantis.components.python_components import Limits, component

CATEGORY = 'Inputs'


@component(category=CATEGORY, icon='mdi-tune-variant', widget='slider')
def number_slider(
    value: float = 1.0, minimum: float = 0.0, maximum: float = 10.0, step: float = 0.01
) -> float:
    """A number to drag. Set its range in the Node tab."""
    return min(max(value, minimum), maximum)


@component(category=CATEGORY, icon='mdi-numeric', widget='slider')
def integer_slider(value: int = 5, minimum: int = 0, maximum: int = 50, step: int = 1) -> int:
    """A whole number to drag. Set its range in the Node tab."""
    return min(max(value, minimum), maximum)


@component(category=CATEGORY, icon='mdi-toggle-switch-outline', widget='toggle')
def toggle(value: bool = True) -> bool:
    """On or off."""
    return value


@component(category=CATEGORY, icon='mdi-axis-arrow')
def vector(x: float = 0.0, y: float = 0.0, z: float = 1.0) -> tuple[float, float, float]:
    """A direction or a point, from its coordinates."""
    return x, y, z


@component(category=CATEGORY, icon='mdi-dots-horizontal')
def series(
    start: float = 0.0, step: float = 1.0, count: Annotated[int, Limits(1, 100)] = 10
) -> np.ndarray:
    """Numbers with the same step between them."""
    return start + step * np.arange(count)


@component(category=CATEGORY, icon='mdi-arrow-expand-horizontal', name='Range')
def number_range(
    start: float = 0.0, end: float = 1.0, count: Annotated[int, Limits(1, 100)] = 10
) -> np.ndarray:
    """Numbers spread evenly from start to end, both included."""
    return np.linspace(start, end, count)


@component(category=CATEGORY, icon='mdi-dice-multiple-outline')
def random_numbers(
    minimum: float = 0.0,
    maximum: float = 1.0,
    count: Annotated[int, Limits(1, 100)] = 10,
    seed: Annotated[int, Limits(0, 100)] = 0,
) -> np.ndarray:
    """Random numbers; the same seed gives the same numbers."""
    return np.random.default_rng(seed).uniform(minimum, maximum, count)


@component(category=CATEGORY, icon='mdi-text-box-outline', widget='panel')
def panel(value: Any) -> Any:
    """Shows the value of what is wired into it, and passes it on."""
    return value
