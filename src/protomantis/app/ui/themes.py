"""The light and dark themes, which Vuetify and the server both read."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ThemeName = Literal['dark', 'light']
AccentName = Literal['pink', 'lime', 'amber', 'green', 'blue', 'purple']
HexColor = Annotated[str, Field(pattern=r'^#[0-9a-fA-F]{6}$')]


class ThemeColors(BaseModel):
    """A theme's palette; Vuetify's names for the colors are the aliases."""

    model_config = ConfigDict(extra='forbid', frozen=True, validate_by_name=True)

    background: HexColor
    surface: HexColor
    secondary: HexColor
    error: HexColor
    on_background: HexColor = Field(alias='on-background')
    on_surface: HexColor = Field(alias='on-surface')
    # Not Vuetify colors: what the server draws in the 3D view.
    viewport: HexColor
    geometry: HexColor


class Accent(BaseModel):
    """The color for what is selected, active or on.

    ``bright`` is for the dark theme, and for the logo and geometry in both; ``deep`` is dark enough
    for text and thin lines in the light theme.
    """

    model_config = ConfigDict(extra='forbid', frozen=True)

    bright: HexColor
    deep: HexColor


class Theme(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

    dark: bool
    colors: ThemeColors


THEMES: dict[ThemeName, Theme] = {
    'dark': Theme(
        dark=True,
        colors=ThemeColors(
            background='#181818',
            surface='#212121',
            secondary='#6b7490',
            error='#ff5c4d',
            on_background='#dde1ed',
            on_surface='#dde1ed',
            viewport='#181818',
            geometry='#c3c8d2',
        ),
    ),
    'light': Theme(
        dark=False,
        colors=ThemeColors(
            background='#f5f5f5',
            surface='#ffffff',
            secondary='#6b7490',
            error='#c62800',
            on_background='#1c1f28',
            on_surface='#1c1f28',
            viewport='#f5f5f5',
            geometry='#aab1bf',
        ),
    ),
}

# None is a red or an orange-red, which would read as an error.
ACCENTS: dict[str, Accent] = {
    'pink': Accent(bright='#ff8ac2', deep='#b81f68'),
    'lime': Accent(bright='#c0e62e', deep='#557200'),
    'amber': Accent(bright='#ffb627', deep='#945300'),
    'green': Accent(bright='#5fd98a', deep='#127245'),
    'blue': Accent(bright='#45b4ff', deep='#0b63a8'),
    'purple': Accent(bright='#b67aff', deep='#7626dd'),
}


def get_theme(dark_theme: bool) -> Theme:
    return THEMES['dark' if dark_theme else 'light']


def build_vuetify_themes(accent: str) -> dict[str, dict]:
    """The themes as Vuetify's ``theme.themes`` option takes them, with the accent as primary."""
    themes = {}
    for name, theme in THEMES.items():
        themes[name] = theme.model_dump(by_alias=True)
        color = ACCENTS[accent].bright if theme.dark else ACCENTS[accent].deep
        themes[name]['colors']['primary'] = color
    return themes


def convert_hex_to_rgb(color: str) -> tuple[float, float, float]:
    """A color such as ``#ff8000`` as red, green and blue from 0 to 1, as VTK takes them."""
    red, green, blue = (int(color[start : start + 2], 16) / 255 for start in (1, 3, 5))
    return red, green, blue
