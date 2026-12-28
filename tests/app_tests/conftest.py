from collections.abc import Generator
from pathlib import Path

import pytest


@pytest.fixture(scope='session', autouse=True)
def wasm_folder(tmp_path_factory: pytest.TempPathFactory) -> Generator[Path]:
    """Stands in for VTK's browser build, which the app downloads and no server test needs."""
    folder = tmp_path_factory.mktemp('wasm')
    (folder / 'vtkWebAssembly.mjs').touch()
    (folder / 'vtkWebAssembly.wasm').touch()
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv('VTK_WASM_DIR_OVERRIDE', str(folder))
        yield folder
