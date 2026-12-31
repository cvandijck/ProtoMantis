"""Adds the browser's script, set up with the names of the state keys and triggers it uses."""

import json

from trame.widgets import client
from trame_server import Server

from protomantis.app.state import AppState
from protomantis.app.ui.actions import GraphActions
from protomantis.app.ui.logo import build_logo
from protomantis.app.ui.style import ASSETS_PATH, build_svg_data_uri
from protomantis.app.ui.themes import ACCENTS

SCRIPT_PATH = ASSETS_PATH / 'js' / 'protomantis.js'
CANVAS_REF = 'graph_canvas'
FILE_INPUT_REF = 'graph_file'
THEME_STORAGE_KEY = 'protomantis.theme'
ACCENT_STORAGE_KEY = 'protomantis.accent'
GRAPH_STORAGE_KEY = 'protomantis.graph'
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
            'fileId': state.graph.name.file_id,
            'hasPath': state.graph.name.has_path,
            'keptDocument': state.graph.name.kept_document,
            'message': state.graph.name.message,
            'hasMessage': state.graph.name.has_message,
        },
        'triggers': {
            'addNode': server.trigger_name(actions.add_node),
            'removeItems': server.trigger_name(actions.remove_items),
            'duplicateNodes': server.trigger_name(actions.duplicate_nodes),
            'moveNodes': server.trigger_name(actions.move_nodes),
            'moveWire': server.trigger_name(actions.move_wire),
            'setInput': server.trigger_name(actions.set_input),
            'openDocument': server.trigger_name(actions.open_document),
            'restoreDocument': server.trigger_name(actions.restore_document),
            'serializeDocument': server.trigger_name(actions.serialize_document),
            'saveToPath': server.trigger_name(actions.save_to_path),
            'confirmSaved': server.trigger_name(actions.confirm_saved),
            'undo': server.trigger_name(actions.undo),
            'redo': server.trigger_name(actions.redo),
        },
        'canvasRef': CANVAS_REF,
        'fileInputRef': FILE_INPUT_REF,
        'themeStorageKey': THEME_STORAGE_KEY,
        'accentStorageKey': ACCENT_STORAGE_KEY,
        'graphStorageKey': GRAPH_STORAGE_KEY,
        'accents': {
            name: {
                'colors': accent.model_dump(),
                'logo': build_svg_data_uri(build_logo(accent.bright)),
            }
            for name, accent in ACCENTS.items()
        },
        'maxResults': MAX_SEARCH_RESULTS,
    }
    return client.Script(
        f'{SCRIPT_PATH.read_text(encoding="utf-8")}\nsetupProtoMantis({json.dumps(config)});\n'
    )


def build_restore_appearance_expression(dark_theme_key: str, accent_key: str) -> str:
    """Client expression: apply this browser's own theme and accent, and tell the server."""
    return (
        f'$vuetify.theme.change(utils.protomantis.readTheme({_ACTIVE_THEME})); '
        f"{dark_theme_key} = {_ACTIVE_THEME} === 'dark'; "
        f'{accent_key} = utils.protomantis.readAccent({accent_key}); '
        f'utils.protomantis.applyAccent($vuetify.theme, {accent_key});'
    )


def build_toggle_theme_expression(dark_theme_key: str) -> str:
    """Client expression: switch between the themes, keep the choice and tell the server."""
    return (
        f'$vuetify.theme.toggle(); utils.protomantis.writeTheme({_ACTIVE_THEME}); '
        f"{dark_theme_key} = {_ACTIVE_THEME} === 'dark';"
    )


def build_choose_accent_expression(accent_key: str, accent: str) -> str:
    """Client expression: change the accent, keep the choice and tell the server."""
    return (
        f"{accent_key} = '{accent}'; utils.protomantis.writeAccent('{accent}'); "
        f"utils.protomantis.applyAccent($vuetify.theme, '{accent}');"
    )
