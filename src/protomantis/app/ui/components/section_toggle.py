"""A heading that opens and closes the rows under it."""

import trame.widgets.vuetify3 as v3
from trame.widgets import html


class SectionToggle(html.Button):
    """A heading with a count. All arguments are client-side expressions.

    ``open_keys`` is the state variable that lists what is open, and ``key`` is this heading in it.
    """

    def __init__(self, open_keys: str, key: str, label: str, count: str) -> None:
        is_open = f'{open_keys}.includes({key})'
        super().__init__(
            classes='section-toggle section-label',
            type='button',
            click=(
                f'{open_keys} = {is_open}'
                f' ? {open_keys}.filter((item) => item !== {key}) : [...{open_keys}, {key}]'
            ),
            raw_attrs=[f':aria-expanded="{is_open}"'],
        )
        with self:
            v3.VIcon(icon=(f"{is_open} ? 'mdi-chevron-down' : 'mdi-chevron-right'",))
            html.Span(v_text=(label,))
            html.Span(v_text=(count,), classes='section-toggle__count mono')
