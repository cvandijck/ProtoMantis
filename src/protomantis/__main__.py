import argparse
import logging
import sys
from pathlib import Path

from protomantis import __version__
from protomantis.app.app import App
from protomantis.app.config import AppConfig
from protomantis.exceptions import CodedError, InputFileError
from protomantis.logging import configure_logging, convert_logging_level

LOGGER = logging.getLogger('protomantis')


def run(
    graph_path: Path | None,
    component_paths: list[Path],
    host: str,
    port: int,
    open_browser: bool,
) -> None:
    """Start the app and serve it until it is stopped.

    Raises:
        InputFileError: If the graph or a component path does not exist.
    """
    for path in [graph_path, *component_paths]:
        if path is not None and not path.exists():
            raise InputFileError(f'{path} does not exist')

    config = AppConfig()
    config = config.model_copy(
        update={'component_paths': (*config.component_paths, *component_paths)}
    )
    app = App(config=config, graph_path=graph_path)
    LOGGER.info(f'Running protomantis {__version__} on http://{host}:{port}')
    app.start(host=host, port=port, open_browser=open_browser)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='protomantis',
        description='Visual, node-based design of geometry in Python',
    )
    parser.add_argument(
        'graph',
        type=Path,
        nargs='?',
        help='Graph file to open (.yaml or .json)',
    )
    parser.add_argument(
        '--components',
        type=Path,
        action='append',
        default=[],
        help='Python file, or folder of them, with components to add; can be repeated',
    )
    parser.add_argument(
        '--host', default='localhost', help='Address to serve on (default: localhost)'
    )
    parser.add_argument('--port', type=int, default=8080, help='Port to serve on (default: 8080)')
    parser.add_argument('--no-browser', action='store_true', help="Don't open a browser")
    # trame reads this one by itself
    parser.add_argument('--authKey', help='Key that a browser needs to connect')
    parser.add_argument('--log-file', type=Path, help='Also write the log to this file')
    parser.add_argument('--log-level', default='INFO', help='DEBUG, INFO, WARNING or ERROR')
    parser.add_argument('--version', action='version', version=f'%(prog)s {__version__}')
    return parser


def main() -> None:
    args = build_parser().parse_args()
    configure_logging(level=convert_logging_level(args.log_level), log_file_path=args.log_file)

    try:
        run(
            graph_path=args.graph,
            component_paths=args.components,
            host=args.host,
            port=args.port,
            open_browser=not args.no_browser,
        )
    except CodedError as error:
        LOGGER.error(error)
        sys.exit(error.exit_code)


if __name__ == '__main__':
    main()
