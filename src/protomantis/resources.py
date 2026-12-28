from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / 'data'


def get_resource_path(relative_path: Path | str | None = None) -> Path:
    """The path of a file in the package's data folder, or of the folder itself."""
    if relative_path is None:
        return DATA_PATH
    return DATA_PATH / relative_path
