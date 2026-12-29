"""The stylesheet and the icons, inlined into the page so they need no file route."""

import base64
import re
from pathlib import Path

ASSETS_PATH = Path(__file__).parent / 'assets'


def build_svg_data_uri(svg: str) -> str:
    encoded = base64.b64encode(svg.encode()).decode('ascii')
    return f'data:image/svg+xml;base64,{encoded}'


def read_stylesheet() -> str:
    """The app's CSS with its imports filled in, and the app's own icons."""
    css_path = ASSETS_PATH / 'css'
    styles = re.sub(
        r'@import "\./([^"]+)";',
        lambda match: (css_path / match.group(1)).read_text(encoding='utf-8'),
        (css_path / 'app.css').read_text(encoding='utf-8'),
    )
    icons = [
        f'.own-icon--{path.stem} {{'
        f' --icon: url("{build_svg_data_uri(path.read_text(encoding="utf-8"))}"); }}'
        for path in sorted((ASSETS_PATH / 'icons').glob('*.svg'))
    ]
    return '\n'.join([styles, *icons])


def get_own_icon(name: str) -> str:
    """The name to give a ``VIcon`` for ``assets/icons/<name>.svg``.

    Vuetify puts a name it does not know on the icon as CSS classes, which ``.own-icon`` masks.
    """
    return f'own-icon own-icon--{name}'
