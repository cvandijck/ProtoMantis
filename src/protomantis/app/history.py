"""Undo and redo, by keeping the document as it was before each edit."""

import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from protomantis.graph.document import GraphDocument

# Edits of the same input that follow each other this fast, in seconds, are one step.
MERGE_WINDOW = 1.0
MAX_STEPS = 100


@dataclass(eq=False)
class GraphFile:
    """The file that a graph is saved to, if it has one yet."""

    # What the file holds, or what a graph without a file started as
    saved_document: GraphDocument
    # Only for the graph of the command line: other files are the browser's, which knows them by id
    path: Path | None = None
    id: str = field(default_factory=lambda: uuid4().hex)


@dataclass(frozen=True)
class HistoryStep:
    """A document with its file, so that undoing "New" also goes back to the file before it."""

    document: GraphDocument
    file: GraphFile


class History:
    """The documents to go back to and forward to."""

    def __init__(self) -> None:
        self._undo_steps: list[HistoryStep] = []
        self._redo_steps: list[HistoryStep] = []
        self._last_key: str | None = None
        self._last_time = 0.0

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_steps)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_steps)

    def record(self, step: HistoryStep, merge_key: str | None = None) -> None:
        """Keep the step to go back to, as the document is before an edit.

        Edits with the same ``merge_key`` in quick succession, such as a slider's, undo as one.
        """
        now = time.monotonic()
        is_same_edit = merge_key is not None and merge_key == self._last_key
        if not (is_same_edit and now - self._last_time < MERGE_WINDOW):
            self._undo_steps = [*self._undo_steps[-MAX_STEPS + 1 :], step]
        self._redo_steps.clear()
        self._last_key = merge_key
        self._last_time = now

    def undo(self, current: HistoryStep) -> HistoryStep:
        """The step before the last edit; ``current`` is the one to redo."""
        self._redo_steps.append(current)
        self._last_key = None
        return self._undo_steps.pop()

    def redo(self, current: HistoryStep) -> HistoryStep:
        """The step before the last undo; ``current`` is the one to undo."""
        self._undo_steps.append(current)
        self._last_key = None
        return self._redo_steps.pop()

    def clear(self) -> None:
        self._undo_steps.clear()
        self._redo_steps.clear()
        self._last_key = None
