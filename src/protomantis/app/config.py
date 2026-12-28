"""The settings of the app, from the command line or the environment."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from protomantis.app.ui.themes import AccentName, ThemeName


class AppConfig(BaseSettings):
    """Settings come from ``PROTOMANTIS_*`` environment variables, unless given as arguments."""

    model_config = SettingsConfigDict(env_prefix='PROTOMANTIS_', env_ignore_empty=True)

    # Each browser remembers its own theme and accent; these are for its first visit.
    default_theme: ThemeName = 'dark'
    default_accent: AccentName = 'pink'
    # The most updates of the 3D view per second pushed to the browser.
    max_update_rate: int = Field(default=20, gt=0)
    # Python files, or folders of them, with functions and classes marked as components.
    component_paths: tuple[Path, ...] = ()
