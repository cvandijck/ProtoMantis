"""Undo and redo, by keeping the document as it was before each edit."""

import time

from protomantis.graph.document import GraphDocument

# Edits of the same input that follow each other this fast, in seconds, are one step.
MERGE_WINDOW = 1.0
MAX_STEPS = 100


class History:
    """The documents to go back to and forward to."""

    def __init__(self) -> None:
        self._undo_steps: list[GraphDocument] = []
        self._redo_steps: list[GraphDocument] = []
        self._last_key: str | None = None
        self._last_time = 0.0

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_steps)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_steps)

    def record(self, document: GraphDocument, merge_key: str | None = None) -> None:
        """Keep the document as it is before an edit.

        Edits with the same ``merge_key`` in quick succession, such as a slider's, undo as one.
        """
        now = time.monotonic()
        is_same_edit = merge_key is not None and merge_key == self._last_key
        if not (is_same_edit and now - self._last_time < MERGE_WINDOW):
            self._undo_steps = [*self._undo_steps[-MAX_STEPS + 1 :], document]
        self._redo_steps.clear()
        self._last_key = merge_key
        self._last_time = now

    def undo(self, document: GraphDocument) -> GraphDocument:
        """The document before the last edit; ``document`` is the one to redo."""
        self._redo_steps.append(document)
        self._last_key = None
        return self._undo_steps.pop()

    def redo(self, document: GraphDocument) -> GraphDocument:
        """The document before the last undo; ``document`` is the one to undo."""
        self._undo_steps.append(document)
        self._last_key = None
        return self._redo_steps.pop()

    def clear(self) -> None:
        self._undo_steps.clear()
        self._redo_steps.clear()
        self._last_key = None
