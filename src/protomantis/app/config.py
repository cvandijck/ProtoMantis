"""The settings of the app, from the command line or the environment."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    """Settings come from ``PROTOMANTIS_*`` environment variables, unless given as arguments."""

    model_config = SettingsConfigDict(env_prefix='PROTOMANTIS_', env_ignore_empty=True)

    default_theme: Literal['dark', 'light'] = 'dark'
    # The most updates of the 3D view per second pushed to the browser.
    max_update_rate: int = Field(default=20, gt=0)
    # Python files, or folders of them, with functions and classes marked as components.
    component_paths: tuple[Path, ...] = ()
