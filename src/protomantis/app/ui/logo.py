"""The logo: a mantis with raised forelegs that is also an M, in shades of the accent."""

import colorsys
import math
from dataclasses import dataclass

from protomantis.app.ui.themes import convert_hex_to_rgb


@dataclass(frozen=True)
class Face:
    """A triangle of the logo, and how its shade differs from the accent.

    A ``lightness`` below 0 goes that share of the way to black, and one above 0 to white.
    """

    points: str
    lightness: float
    saturation: float


FACES = (
    # The head is the accent itself
    Face(points='20,3 44,3 32,25', lightness=0, saturation=1),
    Face(points='10,13 32,35 32,60', lightness=0.45, saturation=0.7),
    Face(points='54,13 32,35 32,60', lightness=-0.3, saturation=0.75),
    Face(points='10,13 2,61 18,40', lightness=-0.14, saturation=0.8),
    Face(points='54,13 62,61 46,40', lightness=-0.52, saturation=0.6),
)

# The loading animation: one loop, and the shares of it at which the logo starts building, is whole
# and starts to fade.
LOOP_SECONDS = 4
BUILD_FROM, BUILD_UNTIL, HOLD_UNTIL = 0.02, 0.6, 0.88
# The body, the forelegs, then the head. The faces are about equally large, and get equal time.
BUILD_ORDER = (1, 2, 3, 4, 0)
# The share of a face's time in which its wires are drawn; the closed outline then stays a moment.
WIRES_SHARE = 0.8


def build_logo(accent_color: str) -> str:
    """The logo as an SVG image, for an accent such as ``#ff8ac2``.

    A bright accent gives a logo that stands out on dark and light backgrounds.
    """
    faces = ''.join(
        f'<polygon points="{face.points}" fill="{compute_shade(color=accent_color, face=face)}"/>'
        for face in FACES
    )
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{faces}</svg>'


def compute_shade(color: str, face: Face) -> str:
    hue, lightness, saturation = colorsys.rgb_to_hls(*convert_hex_to_rgb(color))

    room = 1 - lightness if face.lightness > 0 else lightness
    shade = colorsys.hls_to_rgb(
        hue, lightness + face.lightness * room, saturation * face.saturation
    )
    return '#' + ''.join(f'{round(255 * channel):02x}' for channel in shade)


def build_loading_logo() -> str:
    """The logo building itself up, as the app does: nodes, wires between them, then geometry.

    It goes inline in a page that sets ``--logo-shade-<index>`` to the shade of each of ``FACES``,
    so that the page can still change the accent. Without animation it is the still logo.
    """
    name = 'logo-loading'
    styles = [
        _build_animation(name=name, steps=f'0%,{HOLD_UNTIL:.0%}{{opacity:1}}100%{{opacity:0}}')
    ]
    ghosts, shapes = [], []
    build_time = (BUILD_UNTIL - BUILD_FROM) / len(BUILD_ORDER)

    for position, index in enumerate(BUILD_ORDER):
        points = FACES[index].points
        polygon = f'<polygon points="{points}" fill="var(--logo-shade-{index})"'
        starts_at = BUILD_FROM + position * build_time
        closes_at = starts_at + build_time

        # The solid face takes the place of its outline
        face_name, outline_name = f'{name}-face-{index}', f'{name}-outline-{index}'
        styles.append(_build_switch(name=face_name, share=closes_at, is_shown_after=True))
        styles.append(_build_switch(name=outline_name, share=closes_at, is_shown_after=False))

        # Each corner is a node, from which a wire grows to the next one
        corners = [tuple(map(float, point.split(','))) for point in points.split()]
        wire_time = WIRES_SHARE * build_time / len(corners)
        outline = []
        for corner, (x, y) in enumerate(corners):
            next_x, next_y = corners[(corner + 1) % len(corners)]
            length = math.hypot(next_x - x, next_y - y)
            angle = math.degrees(math.atan2(next_y - y, next_x - x))
            wire_starts_at = starts_at + corner * wire_time
            node_name, wire_name = f'{name}-node-{index}{corner}', f'{name}-wire-{index}{corner}'
            styles.append(_build_switch(name=node_name, share=wire_starts_at, is_shown_after=True))
            styles.append(
                _build_animation(
                    name=wire_name,
                    steps=(
                        f'0%,{wire_starts_at:.2%}{{transform:scaleX(0)}}'
                        f'{wire_starts_at + wire_time:.2%},100%{{transform:none}}'
                    ),
                )
            )
            outline.append(
                f'<g transform="translate({x:g} {y:g}) rotate({angle:.2f})">'
                f'<path class="{wire_name}" d="M0 0H{length:.2f}"/></g>'
                f'<circle class="{node_name}" cx="{x:g}" cy="{y:g}" r="1.8" stroke="none"/>'
            )

        ghosts.append(f'{polygon}/>')
        shapes.append(
            f'{polygon} class="{face_name}"/>'
            f'<g class="{outline_name}" opacity="0" fill="var(--logo-shade-0)"'
            f' stroke="var(--logo-shade-0)" stroke-width="0.9">{"".join(outline)}</g>'
        )

    styles.append(f'@media (prefers-reduced-motion:reduce){{.{name},.{name} *{{animation:none}}}}')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" aria-hidden="true">'
        f'<style>{"".join(styles)}</style>'
        # A faint copy, so that the shape reads from the first moment
        f'<g opacity="0.12">{"".join(ghosts)}</g>'
        f'<g class="{name}">{"".join(shapes)}</g></svg>'
    )


def _build_animation(name: str, steps: str, timing: str = 'linear') -> str:
    return (
        f'.{name}{{animation:{name} {LOOP_SECONDS}s {timing} infinite}}@keyframes {name}{{{steps}}}'
    )


def _build_switch(name: str, share: float, is_shown_after: bool) -> str:
    """Show or hide a part at once, at a share of the loop."""
    before, after = (0, 1) if is_shown_after else (1, 0)
    return _build_animation(
        name=name,
        steps=f'0%{{opacity:{before}}}{share:.2%},100%{{opacity:{after}}}',
        timing='step-end',
    )
