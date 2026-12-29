"""The logo: a mantis with raised forelegs that is also an M, in shades of the accent."""

import colorsys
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

LOOP_SECONDS = 4


@dataclass(frozen=True)
class Motion:
    """How a face moves in one loop of the loading animation, as the steps of a CSS animation."""

    # The point of the logo that the face turns around
    pivot: str
    easing: str
    steps: str


# The mantis looks around while it folds its forelegs, strikes, and rests. Every motion starts and
# ends at the still logo. The keys are indices in FACES.
MOTIONS = {
    0: Motion(
        pivot='32px 25px',
        easing='ease-in-out',
        steps=(
            '0%{transform:none}12%,20%{transform:rotate(-14deg)}30%,40%{transform:rotate(10deg)}'
            '46%{transform:translateY(3px)}56%,100%{transform:none}'
        ),
    ),
    3: Motion(
        pivot='10px 13px',
        easing='cubic-bezier(.4,0,.2,1)',
        steps=(
            '0%{transform:none}18%,40%{transform:rotate(-34deg)}'
            '46%{transform:rotate(12deg)}56%,100%{transform:none}'
        ),
    ),
    4: Motion(
        pivot='54px 13px',
        easing='cubic-bezier(.4,0,.2,1)',
        steps=(
            '0%{transform:none}18%,40%{transform:rotate(34deg)}'
            '46%{transform:rotate(-12deg)}56%,100%{transform:none}'
        ),
    ),
}
# The forelegs fold behind the body
DRAWING_ORDER = (3, 4, 1, 2, 0)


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
    """The logo as a mantis that looks around, folds its forelegs and strikes.

    It goes inline in a page that sets ``--logo-shade-<index>`` to the shade of each of ``FACES``,
    so that the page can still change the accent. Without animation it is the still logo.
    """
    styles, ghosts, shapes = [], [], []
    for index in DRAWING_ORDER:
        polygon = f'<polygon points="{FACES[index].points}" fill="var(--logo-shade-{index})"'
        ghosts.append(f'{polygon}/>')

        motion = MOTIONS.get(index)
        if motion is None:
            shapes.append(f'{polygon}/>')
            continue
        name = f'logo-loading-{index}'
        styles.append(
            f'.{name}{{transform-origin:{motion.pivot};'
            f'animation:{name} {LOOP_SECONDS}s {motion.easing} infinite}}'
            f'@keyframes {name}{{{motion.steps}}}'
        )
        shapes.append(f'{polygon} class="{name}"/>')

    styles.append('@media (prefers-reduced-motion:reduce){.logo-loading *{animation:none}}')
    return (
        # The strike reaches past the edges
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" overflow="visible"'
        f' aria-hidden="true"><style>{"".join(styles)}</style>'
        # A faint copy marks the pose that the mantis returns to
        f'<g opacity="0.12">{"".join(ghosts)}</g>'
        f'<g class="logo-loading">{"".join(shapes)}</g></svg>'
    )
