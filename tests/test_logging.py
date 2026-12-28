import logging

import pytest

from protomantis.logging import configure_logging, convert_logging_level


@pytest.fixture(autouse=True)
def restored_logging():
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    levels = {name: logging.getLogger(name).level for name in logging.root.manager.loggerDict}
    yield
    root.handlers[:] = handlers
    root.setLevel(level)
    for name in list(logging.root.manager.loggerDict):
        logging.getLogger(name).setLevel(levels.get(name, logging.NOTSET))


def test_package_loggers_log_info_and_others_warning():
    existing = logging.getLogger('protomantis.test_logging_existing')

    configure_logging(level=logging.INFO, external_log_level=logging.WARNING)

    created_later = logging.getLogger('protomantis.test_logging_created_later')
    assert existing.isEnabledFor(logging.INFO)
    assert created_later.isEnabledFor(logging.INFO)
    assert not created_later.isEnabledFor(logging.DEBUG)
    assert not logging.getLogger('third_party_lib').isEnabledFor(logging.INFO)
    assert logging.getLogger('third_party_lib').isEnabledFor(logging.WARNING)


def test_only_log_to_file_needs_a_file():
    with pytest.raises(ValueError, match='log_file_path'):
        configure_logging(only_log_to_file=True)


@pytest.mark.parametrize(('name', 'level'), [('debug', logging.DEBUG), ('INFO', logging.INFO)])
def test_convert_logging_level_ignores_case(name, level):
    assert convert_logging_level(name) == level


def test_convert_logging_level_rejects_unknown_names():
    with pytest.raises(ValueError, match='Invalid log level'):
        convert_logging_level('loud')
