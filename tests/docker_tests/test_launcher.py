"""The launcher of the Docker image."""

import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[2] / 'docker' / 'launcher.py'


def test_list_of_sessions_is_never_half_written(tmp_path: Path):
    spec = importlib.util.spec_from_file_location('launcher', SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    list_path = tmp_path / 'sessions.txt'
    session_list = launcher.SessionList(str(list_path))
    first = {'a': {'host': '127.0.0.1', 'port': 9001}}
    session_list.update(first)

    # Apache opens the list just before the launcher changes it
    with list_path.open(encoding='utf-8') as open_list:
        session_list.update(first | {'b': {'host': '127.0.0.1', 'port': 9002}})
        assert open_list.read() == 'a 127.0.0.1:9001\n'

    assert list_path.read_text(encoding='utf-8') == 'a 127.0.0.1:9001\nb 127.0.0.1:9002\n'
