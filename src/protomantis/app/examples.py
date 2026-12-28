"""The example graphs that come with the app."""

from protomantis.graph.document import GraphDocument
from protomantis.resources import get_resource_path

EXAMPLES_FOLDER = 'examples'


def list_examples() -> list[str]:
    return sorted(path.stem for path in get_resource_path(EXAMPLES_FOLDER).glob('*.json'))


def load_example(name: str) -> GraphDocument:
    """Load an example by its name.

    Raises:
        KeyError: If there is no such example.
    """
    if name not in list_examples():
        raise KeyError(f'there is no example {name!r}')
    path = get_resource_path(EXAMPLES_FOLDER) / f'{name}.json'
    return GraphDocument.model_validate_json(path.read_text(encoding='utf-8'))
