"""A component: a building block with typed inputs and outputs, and the call that runs it."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from protomantis.graph.ports import PortType


@dataclass(frozen=True)
class InputPort:
    """An input of a component.

    An input that is not required and has neither a value nor a wire is left out of the call.
    """

    name: str
    type: PortType
    default: Any = None
    is_required: bool = False
    description: str = ''
    # Whether a new node shows the port; it unfolds to show the others.
    is_shown: bool = True
    # The heading that the port is under in the Node tab, closed at first; empty for a main input.
    group: str = ''


@dataclass(frozen=True)
class OutputPort:
    name: str
    type: PortType
    description: str = ''


@dataclass(frozen=True)
class Component:
    """A building block. ``run`` takes the inputs by name and returns a value per output.

    ``widget`` names a control that a node of the component shows on the canvas, such as a slider.
    """

    id: str
    name: str
    category: str
    inputs: tuple[InputPort, ...]
    outputs: tuple[OutputPort, ...]
    run: Callable[[Mapping[str, Any]], tuple[Any, ...]] = field(repr=False)
    description: str = ''
    icon: str = 'mdi-function-variant'
    widget: str = ''
    # What a graph file uses of the component and the library lacks: its id, or some of its ports.
    missing_names: tuple[str, ...] = ()

    def get_input(self, name: str) -> InputPort:
        """The input with this name.

        Raises:
            KeyError: If the component has no such input.
        """
        for port in self.inputs:
            if port.name == name:
                return port
        raise KeyError(f'{self.name} has no input {name!r}')

    def get_output(self, name: str) -> OutputPort:
        """The output with this name.

        Raises:
            KeyError: If the component has no such output.
        """
        for port in self.outputs:
            if port.name == name:
                return port
        raise KeyError(f'{self.name} has no output {name!r}')
