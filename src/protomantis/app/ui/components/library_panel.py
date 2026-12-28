"""The Components tab: the library, by category or searched."""

import trame.widgets.vuetify3 as v3
from trame.widgets import html
from trame_server.utils.typed_state import TypedState

from protomantis.app.state import LibraryState


class ComponentRow(html.Button):
    """A component to add with a press; ``entry`` is the client-side variable that holds it."""

    def __init__(self, entry: str, click: str, has_category: bool, **kwargs) -> None:
        super().__init__(
            click=click,
            title=(f'{entry}.summary',),
            type='button',
            **{'classes': 'component-row', **kwargs},
        )
        with self:
            v3.VIcon(icon=(f'{entry}.icon',))
            html.Span(v_text=(f'{entry}.name',), classes='component-row__name')
            if has_category:
                html.Span(v_text=(f'{entry}.category',), classes='component-row__category')


class LibraryPanel(html.Div):
    """The browser groups and searches the entries by itself: the whole library is in the state."""

    def __init__(self, state: TypedState[LibraryState]) -> None:
        super().__init__(classes='library-panel')
        entries, query, open_categories = (
            state.name.entries,
            state.name.query,
            state.name.open_categories,
        )
        add_node = 'utils.protomantis.addNode(entry.id)'
        results = f'utils.protomantis.searchLibrary({entries}, {query})'
        is_open = f'{open_categories}.includes(group.name)'

        with self:
            with html.Div(classes='library-panel__search'):
                v3.VTextField(
                    v_model=(query,),
                    placeholder='Search components',
                    prepend_inner_icon='mdi-magnify',
                    density='compact',
                    variant='outlined',
                    clearable=True,
                    hide_details=True,
                )
            with html.Div(v_if=(query,), classes='library-panel__list'):
                ComponentRow(
                    entry='entry',
                    click=add_node,
                    has_category=True,
                    v_for=f'entry in {results}',
                    key=('entry.id',),
                )
                html.Div(
                    'No component has these words.',
                    v_if=(f'!{results}.length',),
                    classes='library-panel__empty',
                )
            with (
                html.Div(v_else=True, classes='library-panel__list'),
                v3.Template(
                    v_for=f'group in utils.protomantis.groupLibrary({entries})',
                    key=('group.name',),
                ),
            ):
                with html.Button(
                    classes='library-panel__category section-label',
                    type='button',
                    click=(
                        f'{open_categories} = {is_open}'
                        f' ? {open_categories}.filter((name) => name !== group.name)'
                        f' : [...{open_categories}, group.name]'
                    ),
                    raw_attrs=[f':aria-expanded="{is_open}"'],
                ):
                    v3.VIcon(icon=(f"{is_open} ? 'mdi-chevron-down' : 'mdi-chevron-right'",))
                    html.Span(v_text=('group.name',))
                    html.Span(v_text=('group.items.length',), classes='library-panel__count mono')
                with v3.Template(v_if=(is_open,)):
                    ComponentRow(
                        entry='entry',
                        click=add_node,
                        has_category=False,
                        v_for='entry in group.items',
                        key=('entry.id',),
                    )
