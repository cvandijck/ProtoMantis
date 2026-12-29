import pytest

from protomantis.app.app import App

# In one process: each app copies VTK's browser build into the same folder of trame-vtklocal
pytestmark = pytest.mark.xdist_group('app')


def test_line_between_graph_and_3d_view_starts_a_resize(app: App):
    """Trame leaves an event it doesn't know out of the page, without a warning."""
    assert '@pointerdown="utils.protomantis.startResize($event)"' in app.layout.html
