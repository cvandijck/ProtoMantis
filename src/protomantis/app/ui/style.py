"""The stylesheet and the icons, inlined into the page so they need no file route."""

import base64
import re
from pathlib import Path

ASSETS_PATH = Path(__file__).parent / 'assets'
APP_ICON_PATH = ASSETS_PATH / 'icons' / 'protomantis-icon.svg'
VIEW_ICON_NAMES = ('view-x', 'view-y', 'view-z')


def read_icon_data_uri(path: Path = APP_ICON_PATH) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
    return f'data:image/svg+xml;base64,{encoded}'


def read_stylesheet() -> str:
    """The app's CSS with its imports filled in, and a mask per icon of its own."""
    css_path = ASSETS_PATH / 'css'
    styles = re.sub(
        r'@import "\./([^"]+)";',
        lambda match: (css_path / match.group(1)).read_text(encoding='utf-8'),
        (css_path / 'app.css').read_text(encoding='utf-8'),
    )
    icon_paths = {
        '.app-logo': APP_ICON_PATH,
        **{f'.{name}': ASSETS_PATH / 'icons' / f'{name}.svg' for name in VIEW_ICON_NAMES},
    }
    masks = [
        f'{selector} {{ -webkit-mask-image: url("{uri}"); mask-image: url("{uri}"); }}'
        for selector, path in icon_paths.items()
        if (uri := read_icon_data_uri(path))
    ]
    return '\n'.join([styles, *masks])
