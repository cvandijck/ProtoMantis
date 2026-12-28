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
