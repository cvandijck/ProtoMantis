"""An icon button with a tooltip that is also its accessible name."""

from collections.abc import Callable
from typing import Any

import trame.widgets.vuetify3 as v3


class ActionButton(v3.VBtn):
    """A ghost icon button. ``label`` and ``is_pressed`` are client-side expressions.

    ``icon`` is a Material Design icon, one from ``get_own_icon``, or a tuple that binds either.
    """

    def __init__(
        self,
        icon: str | tuple[str],
        label: str,
        click: Callable | tuple[Callable, str] | str,
        is_pressed: str | None = None,
        location: str = 'bottom',
        classes: str = 'action-btn',
        **kwargs: Any,
    ) -> None:
        raw_attrs = [f':aria-label="{label}"', *kwargs.pop('raw_attrs', [])]
        if is_pressed is not None:
            raw_attrs.append(f':aria-pressed="!!({is_pressed})"')
        super().__init__(
            icon=True, variant='text', click=click, classes=classes, raw_attrs=raw_attrs, **kwargs
        )
        with self:
            v3.VIcon(icon=icon)
            v3.VTooltip(text=(label,), activator='parent', location=location)
