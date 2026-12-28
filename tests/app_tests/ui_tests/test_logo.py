import colorsys
import re

import pytest

from protomantis.app.ui.logo import build_logo
from protomantis.app.ui.themes import ACCENTS, convert_hex_to_rgb


@pytest.mark.parametrize('accent', ACCENTS)
def test_logo_has_the_accent_and_four_shades_of_its_hue(accent: str):
    color = ACCENTS[accent].bright
    fills = re.findall(r'fill="(#[0-9a-f]{6})"', build_logo(color))
    hues, lightnesses, _ = zip(
        *(colorsys.rgb_to_hls(*convert_hex_to_rgb(fill)) for fill in fills), strict=True
    )
    assert fills[0] == color
    assert hues == pytest.approx([hues[0]] * 5, abs=0.02)
    # The inner left face catches the light, the others lie in the shade
    head, inner_left, inner_right, outer_left, outer_right = lightnesses
    assert inner_left > head > outer_left > inner_right > outer_right
