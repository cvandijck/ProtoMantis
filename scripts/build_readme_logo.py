"""Draw the README's logo, for a light and a dark page: run it after changing the app's logo.

The name is in Roboto Light, as in the title bar, drawn as outlines so that the page needs no font.
"""

from pathlib import Path

import trame_vuetify
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from protomantis.app.ui.components.title_bar import TITLE
from protomantis.app.ui.logo import build_logo
from protomantis.app.ui.themes import ACCENTS

IMAGES_PATH = Path(__file__).resolve().parents[1] / 'docs' / 'images'
# GitHub's text colors
TEXT_COLORS = {'light': '#1f2328', 'dark': '#f0f6fc'}

MARK_SIZE = 64
GAP = 16
FONT_SIZE = 28
LETTER_SPACING = 0.02 * FONT_SIZE


def build_name_path(name: str) -> tuple[str, float]:
    """The name as an SVG path with its top left corner at 0, and its width."""
    fonts_path = Path(trame_vuetify.__file__).parent / 'module' / 'v2-serve' / 'fonts'
    [font_path] = fonts_path.glob('roboto-latin-300.*.woff')
    font = TTFont(font_path)
    glyphs, glyph_names = font.getGlyphSet(), font.getBestCmap()
    scale = FONT_SIZE / font['head'].unitsPerEm  # type: ignore
    baseline = font['OS/2'].sCapHeight * scale  # type: ignore

    pen = SVGPathPen(glyphs, ntos=lambda value: f'{value:.2f}'.rstrip('0').rstrip('.'))
    x = 0.0
    for character in name:
        glyph = glyphs[glyph_names[ord(character)]]  # type: ignore
        # A font's y points up
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale + LETTER_SPACING
    return pen.getCommands(), x - LETTER_SPACING


def main() -> None:
    path, name_width = build_name_path(TITLE.upper())
    width = round(name_width)
    height = MARK_SIZE + GAP + FONT_SIZE
    mark = build_logo(ACCENTS['pink'].bright).replace(
        '<svg ', f'<svg x="{(width - MARK_SIZE) / 2:g}" width="{MARK_SIZE}" height="{MARK_SIZE}" '
    )

    for page, text_color in TEXT_COLORS.items():
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">{mark}'
            f'<path transform="translate(0 {MARK_SIZE + GAP})" d="{path}"'
            f' fill="{text_color}"/></svg>\n'
        )
        (IMAGES_PATH / f'logo-{page}.svg').write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    main()
