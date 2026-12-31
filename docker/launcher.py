"""Start wslink's launcher, with a list of sessions that Apache can read at any moment.

wslink empties the list and then writes it again. Apache refuses a websocket that it looks up in
between, and the page of that session stays on the splash screen.
"""

from pathlib import Path
from typing import Any

from wslink import launcher
from wslink.launcher import ProxyMappingManagerTXT


class SessionList(ProxyMappingManagerTXT):
    """The list, replaced in one step: Apache reads either the old one or the new one."""

    def update(self, sessions: dict[str, dict[str, Any]]) -> None:
        """List ``sessions``, by id, each with the host and port of its process."""
        new_path = f'{self.file_path}.new'
        ProxyMappingManagerTXT(new_path).update(sessions)
        Path(new_path).replace(self.file_path)


if __name__ == '__main__':
    # wslink has no setting for it
    launcher.ProxyMappingManagerTXT = SessionList  # type: ignore
    launcher.start()
