"""The light and dark themes, which Vuetify and the server both read."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ThemeName = Literal['dark', 'light']
HexColor = Annotated[str, Field(pattern=r'^#[0-9a-fA-F]{6}$')]


class ThemeColors(BaseModel):
    """A theme's palette; Vuetify's names for the colors are the aliases."""

    model_config = ConfigDict(extra='forbid', frozen=True, validate_by_name=True)

    background: HexColor
    surface: HexColor
    primary: HexColor
    secondary: HexColor
    on_background: HexColor = Field(alias='on-background')
    on_surface: HexColor = Field(alias='on-surface')
    # Not Vuetify colors: what the server draws in the 3D view.
    viewport: HexColor
    geometry: HexColor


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
            primary='#7cc36a',
            secondary='#6b7490',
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
            primary='#3f8a2e',
            secondary='#6b7490',
            on_background='#1c1f28',
            on_surface='#1c1f28',
            viewport='#f5f5f5',
            geometry='#aab1bf',
        ),
    ),
}


def get_theme(dark_theme: bool) -> Theme:
    return THEMES['dark' if dark_theme else 'light']


def build_vuetify_themes() -> dict[str, dict]:
    """The themes as Vuetify's ``theme.themes`` option takes them."""
    return {name: theme.model_dump(by_alias=True) for name, theme in THEMES.items()}


def convert_hex_to_rgb(color: str) -> tuple[float, float, float]:
    """A color such as ``#ff8000`` as VTK takes it, from 0 to 1."""
    red, green, blue = (int(color[start : start + 2], 16) / 255 for start in (1, 3, 5))
    return red, green, blue
