from protomantis.app.config import AppConfig
from protomantis.app.ui.splash import TRAME_PAGE_PATH, build_page


def test_splash_takes_the_place_of_the_loader_of_trame():
    """Fails when an upgrade of trame changes the page that the splash goes into."""
    page = build_page(trame_page=TRAME_PAGE_PATH.read_text(encoding='utf-8'), config=AppConfig())
    assert '<div id="app"><style>' in page
    assert 'class="splash"' in page
    assert 'loading.tpl' not in page
