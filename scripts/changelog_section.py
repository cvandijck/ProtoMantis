"""Print the CHANGELOG.md section for a release tag, or fail if there is none.

The release workflow runs this first, before anything is published: a tag without its own
CHANGELOG section stops the release. The printed section becomes the GitHub release notes.

A release candidate takes the notes of the version it leads up to: tag ``v0.4.0-rc.1`` reads the
``## [0.4.0]`` section. Empty headings, the template comments and the version links at the end
of the file are dropped from the output; a section with nothing left counts as missing.

Run from the repository root::

    python scripts/changelog_section.py v0.4.0 > notes.md

Standard library only, so CI can run it without installing the project.
"""

import argparse
import re
import sys
from pathlib import Path

CHANGELOG_PATH = Path(__file__).resolve().parents[1] / 'CHANGELOG.md'
TAG_PATTERN = re.compile(r'^v(?P<version>(?P<release>\d+\.\d+\.\d+)(?:-[0-9A-Za-z.-]+)?)$')
COMMENT_PATTERN = re.compile(r'<!--.*?-->', re.DOTALL)
# Keep a Changelog's version links at the end of the file: `[0.4.0]: https://...`
LINK_REFERENCE_PATTERN = re.compile(r'^\[[^\]]+\]:\s.*$', re.MULTILINE)


class ChangelogError(Exception):
    pass


def release_version(tag: str) -> str:
    """The version whose section a tag needs: ``v0.4.0-rc.1`` -> ``0.4.0``."""
    match = TAG_PATTERN.match(tag)
    if not match:
        raise ChangelogError(f'Tag {tag!r} is not vX.Y.Z or vX.Y.Z-<prerelease>')
    return match['release']


def section(changelog: str, version: str) -> str:
    """The body of ``## [version]``, without template comments and empty ``###`` headings."""
    heading = re.compile(rf'^## \[{re.escape(version)}\].*$', re.MULTILINE)
    start = heading.search(changelog)
    if not start:
        raise ChangelogError(f'CHANGELOG.md has no "## [{version}]" section')
    next_heading = re.compile(r'^## ', re.MULTILINE).search(changelog, start.end())
    body = changelog[start.end() : next_heading.start() if next_heading else len(changelog)]
    body = LINK_REFERENCE_PATTERN.sub('', COMMENT_PATTERN.sub('', body))
    body = _drop_empty_subsections(body)
    if not body:
        raise ChangelogError(f'The "## [{version}]" section in CHANGELOG.md is empty')
    return body


def _drop_empty_subsections(body: str) -> str:
    blocks = re.split(r'^(?=### )', body.strip(), flags=re.MULTILINE)
    kept = [_tidy(block) for block in blocks if block.strip() and _has_content(block)]
    return '\n\n'.join(kept)


def _tidy(block: str) -> str:
    # Removed comments leave blank lines between a heading and its first item.
    heading, _, rest = block.strip().partition('\n')
    rest = re.sub(r'\n{3,}', '\n\n', rest.strip())
    return f'{heading}\n{rest}' if heading.startswith('### ') and rest else block.strip()


def _has_content(block: str) -> bool:
    lines = [line for line in block.strip().splitlines() if line.strip()]
    return bool(lines) and not (len(lines) == 1 and lines[0].startswith('### '))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('tag', help='Release tag, e.g. v0.4.0 or v0.4.0-rc.1')
    parser.add_argument('--changelog', type=Path, default=CHANGELOG_PATH)
    args = parser.parse_args()
    try:
        notes = section(args.changelog.read_text(encoding='utf-8'), release_version(args.tag))
    except ChangelogError as error:
        sys.exit(f'error: {error}')
    print(notes)


if __name__ == '__main__':
    main()
