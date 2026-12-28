from typing import Any

from protomantis.components.python_components import ComponentInfo, build_function_component
from protomantis.graph.component import Component


def build_test_component(function: Any) -> Component:
    return build_function_component(
        function=function, component_id=f'test.{function.__name__}', info=ComponentInfo()
    )
