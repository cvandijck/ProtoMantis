import logging
import re
from pathlib import Path
from typing import Literal

DEFAULT_LOGGING_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
PACKAGE_NAME = 'protomantis'
PACKAGE_REGEX = re.compile(rf'^{PACKAGE_NAME}(\.|$)')
MAIN_REGEX = re.compile(r'^__main__$')


def configure_logging(
    level: int = logging.INFO,
    log_format: str = DEFAULT_LOGGING_FORMAT,
    log_file_path: Path | None = None,
    log_file_mode: Literal['w', 'a'] = 'a',
    external_log_level: int = logging.WARNING,
    only_log_to_file: bool = False,
) -> None:
    """Log the package at `level` and every other library at `external_log_level`."""
    if only_log_to_file and log_file_path is None:
        raise ValueError('log_file_path must be provided if only_log_to_file is True')

    root_logger = logging.getLogger()
    root_logger.setLevel(external_log_level)
    formatter = logging.Formatter(log_format)

    # Handlers
    if not only_log_to_file:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(level)
        root_logger.addHandler(console_handler)

    if log_file_path:
        file_handler = logging.FileHandler(filename=log_file_path, mode=log_file_mode)
        file_handler.setFormatter(formatter)
        file_handler.setLevel(level)
        root_logger.addHandler(file_handler)

    # Levels of the loggers that exist already
    for logger in get_all_loggers(include_root=False):
        if PACKAGE_REGEX.match(logger.name) or MAIN_REGEX.match(logger.name):
            logger.setLevel(level)
        else:
            logger.setLevel(external_log_level)

    # Package loggers created after this call inherit the package level, not the root's.
    logging.getLogger(PACKAGE_NAME).setLevel(level)


def get_all_loggers(
    include_root: bool = False, name_regex_filter: re.Pattern | None = None
) -> list[logging.Logger]:
    if not name_regex_filter:
        name_regex_filter = re.compile('.*')
    loggers = [
        logging.getLogger(name)
        for name in logging.root.manager.loggerDict
        if name_regex_filter.match(name)
    ]
    if include_root:
        loggers = [logging.getLogger(), *loggers]
    return loggers


def convert_logging_level(level: str) -> int:
    """The level number of a level name such as ``'info'``, in any case."""
    mapping = logging.getLevelNamesMapping()
    if level.upper() not in mapping:
        raise ValueError(f'Invalid log level: {level}')
    return mapping[level.upper()]
