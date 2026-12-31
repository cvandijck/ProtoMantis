"""The state that the server shares with the browser, a dataclass per part of the UI."""

from dataclasses import dataclass, field
from typing import Any

from trame_server import Server
from trame_server.utils.typed_state import TypedState


@dataclass
class LayoutState:
    drawer: bool = True
    active_tab: str = 'components'
    graph_open: bool = True
    dark_theme: bool = True
    # One of ui/themes.py's accents
    accent: str = 'pink'


@dataclass
class LibraryState:
    # The library's entries as plain data: id, name, category, icon and summary
    entries: list[dict[str, str]] = field(default_factory=list)
    # The browser searches by itself, so typing never waits for the server
    query: str = ''
    open_categories: list[str] = field(default_factory=list)


@dataclass
class GraphState:
    name: str = 'Untitled'
    # A NodeView per node, by node id, as plain data
    nodes: dict[str, Any] = field(default_factory=dict)
    selected_ids: list[str] = field(default_factory=list)
    # The nodes that show all their inputs
    unfolded_ids: list[str] = field(default_factory=list)
    can_undo: bool = False
    can_redo: bool = False
    # The file that the graph is saved to; the browser has the file itself, unless it has a path
    file_id: str = ''
    has_path: bool = False
    has_unsaved_changes: bool = False
    # The graph as each browser keeps it for its next visit, or '' until the first change
    kept_document: str = ''
    # What went wrong with the last edit, for the snackbar
    message: str = ''
    has_message: bool = False
    # Values under the pointer that the server has not confirmed, by "node.input"
    drafts: dict[str, Any] = field(default_factory=dict)
    # Where the search over the canvas is open, or None
    search: dict[str, float] | None = None
    search_query: str = ''
    # The groups of inputs that are open in the Node tab, by "component id/group"
    open_groups: list[str] = field(default_factory=list)


@dataclass
class ViewportState:
    axes_visible: bool = True
    parallel_projection: bool = False
    edges_visible: bool = False


class AppState:
    def __init__(self, server: Server) -> None:
        self.layout = TypedState(server.state, LayoutState)
        self.library = TypedState(server.state, LibraryState)
        self.graph = TypedState(server.state, GraphState)
        self.viewport = TypedState(server.state, ViewportState)
        server.state.client_only(
            self.library.name.query,
            self.library.name.open_categories,
            self.graph.name.drafts,
            self.graph.name.search,
            self.graph.name.search_query,
            self.graph.name.open_groups,
        )
