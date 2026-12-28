"""The stylesheet and the icons, inlined into the page so they need no file route."""

import base64
import re
from pathlib import Path

ASSETS_PATH = Path(__file__).parent / 'assets'
VIEW_ICON_NAMES = ('view-x', 'view-y', 'view-z')


def build_svg_data_uri(svg: str) -> str:
    encoded = base64.b64encode(svg.encode()).decode('ascii')
    return f'data:image/svg+xml;base64,{encoded}'


def read_stylesheet() -> str:
    """The app's CSS with its imports filled in, and a mask per icon of the 3D view's tools."""
    css_path = ASSETS_PATH / 'css'
    styles = re.sub(
        r'@import "\./([^"]+)";',
        lambda match: (css_path / match.group(1)).read_text(encoding='utf-8'),
        (css_path / 'app.css').read_text(encoding='utf-8'),
    )
    masks = []
    for name in VIEW_ICON_NAMES:
        svg = (ASSETS_PATH / 'icons' / f'{name}.svg').read_text(encoding='utf-8')
        uri = build_svg_data_uri(svg)
        masks.append(f'.{name} {{ -webkit-mask-image: url("{uri}"); mask-image: url("{uri}"); }}')
    return '\n'.join([styles, *masks])
