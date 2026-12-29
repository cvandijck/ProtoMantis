from collections.abc import Generator
from pathlib import Path

import pytest
from trame.app import get_server

from protomantis.app.app import App


@pytest.fixture(scope='session', autouse=True)
def wasm_folder(tmp_path_factory: pytest.TempPathFactory) -> Generator[Path]:
    """Stands in for VTK's browser build, which the app downloads and no server test needs."""
    folder = tmp_path_factory.mktemp('wasm')
    (folder / 'vtkWebAssembly.mjs').touch()
    (folder / 'vtkWebAssembly.wasm').touch()
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv('VTK_WASM_DIR_OVERRIDE', str(folder))
        yield folder


@pytest.fixture(scope='session')
def app() -> App:
    return App(server=get_server(name='test', client_type='vue3'))
