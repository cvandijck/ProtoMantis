"""Adds the browser's script, set up with the names of the state keys and triggers it uses."""

import json

from trame.widgets import client
from trame_server import Server

from protomantis.app.state import AppState
from protomantis.app.ui.actions import GraphActions
from protomantis.app.ui.style import ASSETS_PATH

SCRIPT_PATH = ASSETS_PATH / 'js' / 'protomantis.js'
CANVAS_REF = 'graph_canvas'
THEME_STORAGE_KEY = 'protomantis.theme'
MAX_SEARCH_RESULTS = 60

_ACTIVE_THEME = '$vuetify.theme.global.name'


def build_script(server: Server, state: AppState, actions: GraphActions) -> client.Script:
    """A script that gives templates ``utils.protomantis``; add it before what uses it."""
    config = {
        'keys': {
            'drafts': state.graph.name.drafts,
            'search': state.graph.name.search,
            'searchQuery': state.graph.name.search_query,
            'selectedIds': state.graph.name.selected_ids,
        },
        'triggers': {
            'addNode': server.trigger_name(actions.add_node),
            'removeItems': server.trigger_name(actions.remove_items),
            'duplicateNodes': server.trigger_name(actions.duplicate_nodes),
            'moveNodes': server.trigger_name(actions.move_nodes),
            'setInput': server.trigger_name(actions.set_input),
            'openDocument': server.trigger_name(actions.open_document),
            'serializeDocument': server.trigger_name(actions.serialize_document),
            'undo': server.trigger_name(actions.undo),
            'redo': server.trigger_name(actions.redo),
        },
        'canvasRef': CANVAS_REF,
        'themeStorageKey': THEME_STORAGE_KEY,
        'maxResults': MAX_SEARCH_RESULTS,
    }
    return client.Script(
        f'{SCRIPT_PATH.read_text(encoding="utf-8")}\nsetupProtoMantis({json.dumps(config)});\n'
    )


def build_stored_theme_expression(dark_theme_key: str) -> str:
    """Client expression: switch to the theme this browser chose before, and tell the server."""
    return (
        f'$vuetify.theme.change(utils.protomantis.readTheme({_ACTIVE_THEME})); '
        f"{dark_theme_key} = {_ACTIVE_THEME} === 'dark';"
    )


def build_toggle_theme_expression(dark_theme_key: str) -> str:
    """Client expression: switch between the themes, keep the choice and tell the server."""
    return (
        f'$vuetify.theme.toggle(); utils.protomantis.writeTheme({_ACTIVE_THEME}); '
        f"{dark_theme_key} = {_ACTIVE_THEME} === 'dark';"
    )
