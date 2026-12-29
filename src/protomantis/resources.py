from pathlib import Path


def get_resource_path(name: str) -> Path:
    """The path of a file or folder that ships in the package's data folder."""
    return Path(__file__).with_name('data') / name
