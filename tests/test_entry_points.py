"""The console scripts in `pyproject.toml` point at functions that exist."""

import importlib
import tomllib
from pathlib import Path

import pytest

PYPROJECT = Path(__file__).resolve().parents[1] / 'pyproject.toml'
SCRIPTS = tomllib.loads(PYPROJECT.read_text(encoding='utf-8'))['project']['scripts']


@pytest.mark.parametrize('target', SCRIPTS.values(), ids=SCRIPTS.keys())
def test_console_script_target_exists(target):
    module_name, function_name = target.split(':')
    assert callable(getattr(importlib.import_module(module_name), function_name))
