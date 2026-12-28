import subprocess
import sys

import pytest

from protomantis import __version__


def run_console(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, '-m', 'protomantis', *args],
        capture_output=True,
        text=True,
    )


@pytest.mark.console
def test_help_exits_cleanly():
    result = run_console('--help')
    assert result.returncode == 0, result.stderr


@pytest.mark.console
def test_version_prints_the_package_version():
    result = run_console('--version')
    assert result.returncode == 0, result.stderr
    assert __version__ in result.stdout


@pytest.mark.console
def test_missing_graph_file_is_an_input_file_error():
    result = run_console('gone.json', '--no-browser')
    assert result.returncode == 2, result.stderr
    assert 'gone.json' in result.stderr
    assert 'Traceback' not in result.stderr
