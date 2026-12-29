"""The screens around the app: while the browser connects, and once the connection closes.

They replace trame's own. The app serves the page with the splash itself. Where another web server
serves the page, as in the Docker image, this writes one with the splash from trame's built page:

    python -m protomantis.app.ui.splash www/index.html index.html
"""

import json
import re
import sys
from pathlib import Path
from string import Template

from aiohttp import web
from trame_client.module import vue3
from trame_server import Server

from protomantis.app.config import AppConfig
from protomantis.app.ui.components.title_bar import TITLE
from protomantis.app.ui.logo import FACES, build_loading_logo, build_logo, compute_shade
from protomantis.app.ui.scripts import ACCENT_STORAGE_KEY, THEME_STORAGE_KEY
from protomantis.app.ui.style import build_svg_data_uri
from protomantis.app.ui.themes import ACCENTS, THEMES, Accent, Theme

TRAME_PAGE_PATH = Path(vue3.www) / 'index.html'

# The app's stylesheet, themes and script don't exist yet, so it brings its own. The script picks
# this browser's own theme and accent; without a choice, or an unknown one, the defaults stay.
SPLASH = Template(
    """<style>
$palettes
html, body { margin: 0; background: var(--splash-background); }
.splash {
    position: fixed; inset: 0;
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 20px;
    color: var(--splash-text);
    font: 200 20px system-ui, sans-serif; letter-spacing: 0.02em; text-transform: uppercase;
}
.splash svg { width: 96px; height: 96px; }
</style>
<script>
try {
    for (const [name, key] of Object.entries($storage_keys)) {
        document.documentElement.dataset[name] = localStorage.getItem(key);
    }
} catch {
    // Storage is off: the defaults stay
}
</script>
<div class="splash" role="status" aria-label="Loading">$logo<div>$title</div></div>"""
)
# A Vue template, from which Vue drops `<style>`: the styles are inline. It can read the state.
CLOSED = Template(
    """<div role="alert" style="position: fixed; inset: 0;
 display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 20px;
 font: 200 20px system-ui, sans-serif; letter-spacing: 0.02em;"
 :style="$dark_theme ? '$dark' : '$light'">
<img :src="utils.protomantis.getLogo($accent)" alt="" width="96" height="96" />
<div style="text-transform: uppercase;">$title</div>
<div style="font-size: 14px; font-weight: 400;">The connection to the server closed</div>
<a href="" style="padding: 6px 16px; border: 1px solid; border-radius: 6px;
 font-size: 14px; font-weight: 400; color: inherit; text-decoration: none;">Reload</a>
</div>"""
)


def build_page(trame_page: str, config: AppConfig) -> str:
    """Trame's page with the app's title and icon, and the splash in place of trame's loader.

    Raises:
        ValueError: If trame's page changed, and a part to replace is no longer there.
    """
    splash = SPLASH.substitute(
        palettes=_build_palettes(config),
        storage_keys=json.dumps(
            {'splashTheme': THEME_STORAGE_KEY, 'splashAccent': ACCENT_STORAGE_KEY}
        ),
        logo=build_loading_logo(),
        title=TITLE,
    )
    icon_uri = build_svg_data_uri(build_logo(ACCENTS[config.default_accent].bright))
    replacements = {
        r'<title>.*?</title>': f'<title>{TITLE}</title>',
        r'<link rel="icon"[^>]*>': f'<link rel="icon" href="{icon_uri}" />',
        # The app takes the place of what is in this element
        r'<div id="app"></div>': f'<div id="app">{splash}</div>',
        # Would put trame's loader there
        r'<script>\s*fetch\("\./loading\.tpl"\).*?</script>': '',
    }
    page = trame_page
    for pattern, replacement in replacements.items():
        page, count = re.subn(pattern, lambda _, text=replacement: text, page, flags=re.DOTALL)
        if count != 1:
            raise ValueError(f'{count} matches instead of 1 in the page of trame for {pattern}')
    return page


def build_closed_template(dark_theme_key: str, accent_key: str) -> str:
    """The screen for a lost connection, in the theme and the accent that the page has."""
    styles = {
        name: f'background: {theme.colors.background}; color: {theme.colors.on_background}'
        for name, theme in THEMES.items()
    }
    return CLOSED.substitute(
        dark_theme=dark_theme_key,
        accent=accent_key,
        dark=styles['dark'],
        light=styles['light'],
        title=TITLE,
    )


def add_splash_route(server: Server, config: AppConfig) -> None:
    """Serve the page with the splash; a route added at this point goes before trame's own."""
    page = build_page(trame_page=TRAME_PAGE_PATH.read_text(encoding='utf-8'), config=config)

    async def get_page(_: web.Request) -> web.Response:
        # Not cached, or a browser keeps showing an older splash
        return web.Response(
            text=page, content_type='text/html', headers={'Cache-Control': 'no-store'}
        )

    def add_routes(wslink_server) -> None:
        for path in ('/', '/index.html'):
            wslink_server.app.router.add_get(path, get_page)

    server.controller.on_server_bind.add(add_routes)


def _build_palettes(config: AppConfig) -> str:
    """The splash's colors as CSS variables: the defaults, then each theme and accent."""
    rules = [
        _build_theme_rule(selector=':root', theme=THEMES[config.default_theme]),
        _build_accent_rule(selector=':root', accent=ACCENTS[config.default_accent]),
    ]
    for name, theme in THEMES.items():
        rules.append(_build_theme_rule(selector=f':root[data-splash-theme={name}]', theme=theme))
    for name, accent in ACCENTS.items():
        rules.append(
            _build_accent_rule(selector=f':root[data-splash-accent={name}]', accent=accent)
        )
    return '\n'.join(rules)


def _build_theme_rule(selector: str, theme: Theme) -> str:
    colors = theme.colors
    return (
        f'{selector} {{ --splash-background: {colors.background}; '
        f'--splash-text: {colors.on_background}; }}'
    )


def _build_accent_rule(selector: str, accent: Accent) -> str:
    shades = ' '.join(
        f'--logo-shade-{index}: {compute_shade(color=accent.bright, face=face)};'
        for index, face in enumerate(FACES)
    )
    return f'{selector} {{ {shades} }}'


if __name__ == '__main__':
    built_page_path, splash_page_path = map(Path, sys.argv[1:])
    splash_page = build_page(
        trame_page=built_page_path.read_text(encoding='utf-8'), config=AppConfig()
    )
    splash_page_path.write_text(splash_page, encoding='utf-8')
