"""The controls that edit an input's value, on a node and in the Node tab.

``node`` and ``port`` are client-side variables: a ``NodeView`` and one of its ``InputView``s. A
value shows as typed at once, from the drafts, and goes to the server through ``setInput``.
"""

import trame.widgets.vuetify3 as v3
from trame.widgets import html
from trame_server.utils.typed_state import TypedState

from protomantis.app.state import GraphState

# The browser's own double-click selects one word: of -1.5 only the digits, of "1, 2, 3" one number
_SELECT_ON_DOUBLE_CLICK = '@dblclick="$event.target.select()"'
_CHANGE_BY_DRAGGING = '@pointerdown="utils.protomantis.startNumberDrag($event, port)"'


def build_value_expression(state: TypedState[GraphState]) -> str:
    """Client expression: the value of ``port``, or the draft that is on its way to the server."""
    return f"({state.name.drafts}[node.id + '.' + port.name] ?? port.value)"


def build_set_expression(value: str) -> str:
    """Client expression: send ``value``, itself an expression, as the value of ``port``."""
    return f'utils.protomantis.setInput(node.id, port.name, {value})'


class ValueSlider(v3.VSlider):
    def __init__(self, state: TypedState[GraphState], **kwargs) -> None:
        super().__init__(
            model_value=(build_value_expression(state),),
            update_modelValue=build_set_expression('$event'),
            min=('port.minimum',),
            max=('port.maximum',),
            step=('port.step',),
            hide_details=True,
            density='compact',
            track_size=2,
            thumb_size=12,
            raw_attrs=[':aria-label="port.label"'],
            **kwargs,
        )


class AngleDial(html.Div):
    """A dial for degrees, counterclockwise from the right. A small one opens when pressed."""

    def __init__(self, state: TypedState[GraphState], is_large: bool = False) -> None:
        super().__init__(
            title='Turn by 15°, or move farther out to turn by 1°',
            raw_attrs=[
                f'@pointerdown="utils.protomantis.startDialDrag($event, node.id, port,'
                f' {build_value_expression(state)})"'
            ],
            # The number next to it does the same for a keyboard and a screen reader
            aria_hidden='true',
            classes='angle-dial angle-dial--large' if is_large else 'angle-dial',
        )
        turn = f'Number({build_value_expression(state)})'
        face = (
            '<circle class="angle-dial__rim" r="48" />'
            f'<path class="angle-dial__sector" :d="utils.protomantis.buildSector({turn}, 48)" />'
        )
        hand = f':transform="`rotate(${{-{turn}}})`"'
        notches = (
            '<path v-for="notch in 24" :key="notch" d="M46 0H40"'
            " :class=\"['angle-dial__notch', { 'angle-dial__notch--quarter': notch % 6 === 0 }]\""
            ' :transform="`rotate(${15 * notch})`" />'
        )
        with self:
            if not is_large:
                html.Div(
                    f'<svg viewBox="-50 -50 100 100">{face}'
                    f'<path class="angle-dial__hand" d="M0 0H48" {hand} /></svg>',
                    classes='angle-dial__small',
                )
            with html.Div(classes='angle-dial__face'):
                html.Div(
                    f'<svg viewBox="-54 -54 108 108">{face}{notches}'
                    f'<g {hand}><path class="angle-dial__hand" d="M0 0H48" />'
                    '<circle class="angle-dial__grip" cx="48" r="5" /></g></svg>',
                )
                if not is_large:
                    html.Span(v_text=(f"{turn} + '°'",), classes='angle-dial__value mono')


class ValueSwitch(v3.VSwitch):
    def __init__(self, state: TypedState[GraphState], **kwargs) -> None:
        super().__init__(
            model_value=(build_value_expression(state),),
            update_modelValue=build_set_expression('!!$event'),
            color='primary',
            density='compact',
            hide_details=True,
            raw_attrs=[':aria-label="port.label"'],
            **kwargs,
        )


class NumberInput(html.Input):
    def __init__(self, state: TypedState[GraphState]) -> None:
        super().__init__(
            type='number',
            step='any',
            value=(build_value_expression(state),),
            change=build_set_expression('utils.protomantis.parseNumber($event.target.value, port)'),
            classes='bare-input bare-input--number input-row__number',
            raw_attrs=[':aria-label="port.label"', _SELECT_ON_DOUBLE_CLICK, _CHANGE_BY_DRAGGING],
        )


class VectorInput(html.Div):
    def __init__(self, state: TypedState[GraphState]) -> None:
        super().__init__(classes='input-row__vector')
        value = f"({build_value_expression(state)} ?? ['', '', ''])"
        with self:
            html.Input(
                v_for="(axis, index) in ['X', 'Y', 'Z']",
                key=('axis',),
                type='number',
                step='any',
                value=(f'{value}[index]',),
                change=build_set_expression(
                    f'{value}.map((old, i) => i !== index ? old'
                    " : $event.target.value === '' ? '' : Number($event.target.value))"
                ),
                classes='bare-input bare-input--number',
                raw_attrs=[
                    ':aria-label="port.label + \' \' + axis"',
                    _SELECT_ON_DOUBLE_CLICK,
                    _CHANGE_BY_DRAGGING,
                ],
            )


class TextInput(html.Input):
    def __init__(self, state: TypedState[GraphState]) -> None:
        super().__init__(
            value=(build_value_expression(state),),
            change=build_set_expression('$event.target.value'),
            placeholder=("port.type_label === 'Array' ? 'Such as 1, 2, 3' : ''",),
            classes='bare-input input-row__text',
            raw_attrs=[
                ':aria-label="port.label"',
                'spellcheck="false"',
                _SELECT_ON_DOUBLE_CLICK,
            ],
        )


class ChoiceSelect(v3.VSelect):
    def __init__(self, state: TypedState[GraphState]) -> None:
        super().__init__(
            model_value=(build_value_expression(state),),
            update_modelValue=build_set_expression('$event'),
            items=('port.choices',),
            density='compact',
            variant='outlined',
            hide_details=True,
            raw_attrs=[':aria-label="port.label"'],
        )
