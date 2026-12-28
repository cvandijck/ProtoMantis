"""The release gate finds a tag's CHANGELOG section, or refuses the release."""

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[1] / 'scripts' / 'changelog_section.py'

CHANGELOG = """# Changelog

## [Unreleased]
### Added
<!-- new features. -->
- Something in progress.

## [0.4.0] - 2026-12-01
### Added
<!-- new features. -->
- Landmarks.

### Changed
<!-- for changes in existing functionality -->

### Fixed
- Scrollbars.

## [0.3.0] - 2026-11-01
### Added
- Older feature.

## [0.2.0] - 2026-10-01
### Added
<!-- new features. -->

### Fixed
<!-- any bug fixes -->

[Unreleased]: https://example.com/compare/v0.4.0...HEAD
[0.4.0]: https://example.com/releases/v0.4.0
"""


@pytest.fixture(scope='module')
def changelog_section() -> ModuleType:
    spec = importlib.util.spec_from_file_location('changelog_section', SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ('tag', 'version'),
    [('v0.4.0', '0.4.0'), ('v0.4.0-rc.1', '0.4.0'), ('v1.10.2', '1.10.2')],
)
def test_release_version(changelog_section, tag, version):
    assert changelog_section.release_version(tag) == version


@pytest.mark.parametrize('tag', ['0.4.0', 'v0.4', 'vx.y.z', 'v0.4.0+build'])
def test_release_version_rejects_other_tags(changelog_section, tag):
    with pytest.raises(changelog_section.ChangelogError):
        changelog_section.release_version(tag)


def test_section_keeps_content_and_drops_empty_headings(changelog_section):
    assert changelog_section.section(CHANGELOG, '0.4.0') == (
        '### Added\n- Landmarks.\n\n### Fixed\n- Scrollbars.'
    )


def test_section_stops_at_the_next_version(changelog_section):
    assert 'Older feature' not in changelog_section.section(CHANGELOG, '0.4.0')
    assert changelog_section.section(CHANGELOG, '0.3.0') == '### Added\n- Older feature.'


def test_version_links_at_the_end_are_not_content(changelog_section):
    with pytest.raises(changelog_section.ChangelogError, match='empty'):
        changelog_section.section(CHANGELOG, '0.2.0')


@pytest.mark.parametrize('version', ['0.5.0', '0.2.0'])
def test_missing_or_empty_section_is_refused(changelog_section, version):
    with pytest.raises(changelog_section.ChangelogError):
        changelog_section.section(CHANGELOG, version)


def test_cli_fails_without_section(tmp_path):
    changelog = tmp_path / 'CHANGELOG.md'
    changelog.write_text(CHANGELOG, encoding='utf-8')
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), 'v0.5.0', '--changelog', str(changelog)],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert 'no "## [0.5.0]" section' in result.stderr
