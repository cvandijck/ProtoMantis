"""Components that start a graph with a value, and the panel that shows one."""

from typing import Any

from protomantis.components.python_components import component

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


@component(category=CATEGORY, icon='mdi-text-box-outline', widget='panel')
def panel(value: Any) -> Any:
    """Shows the value of what is wired into it, and passes it on."""
    return value
