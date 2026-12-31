"""Opens the app from the Docker image, as people get it: ``make test-docker`` after a build."""

import os
import subprocess
import time
import uuid
from collections.abc import Callable, Generator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, sync_playwright

from protomantis.app.ui.themes import ACCENTS

IMAGE = os.environ.get('PROTOMANTIS_TEST_IMAGE', '')

pytestmark = pytest.mark.skipif(not IMAGE, reason='PROTOMANTIS_TEST_IMAGE names no image')

COMPONENT = """
from protomantis.components.python_components import component


@component(name='Mounted component')
def double(value: float) -> float:
    return 2 * value
"""


def run_docker(*arguments: str) -> str:
    return subprocess.run(
        ['docker', *arguments], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture(scope='module')
def app_url(tmp_path_factory: pytest.TempPathFactory) -> Generator[str]:
    """The app in a container that can't reach the internet, so any download would fail."""
    folder: Path = tmp_path_factory.mktemp('components')
    folder.chmod(0o755)
    (folder / 'mine.py').write_text(COMPONENT, encoding='utf-8')
    name = f'protomantis-test-{uuid.uuid4().hex[:8]}'
    run_docker('network', 'create', '--internal', name)
    try:
        run_docker(
            'run', '--detach', '--name', name, '--network', name,
            '--volume', f'{folder}:/components:ro',
            '--env', 'PROTOMANTIS_COMPONENT_PATHS=["/components"]',
            '--env', 'PROTOMANTIS_DEFAULT_ACCENT=lime',
            IMAGE,
        )  # fmt: skip
        health = ('inspect', '--format', '{{.State.Health.Status}}', name)
        wait_until(
            is_met_func=lambda: run_docker(*health) == 'healthy',
            message='the container is not healthy',
        )
        address = '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'
        yield f'http://{run_docker("inspect", "--format", address, name)}:8080'
        # Shown by pytest when a test fails
        print(run_docker('logs', name))
    finally:
        subprocess.run(['docker', 'rm', '--force', name], check=False, capture_output=True)
        run_docker('network', 'rm', name)


@pytest.fixture(scope='module')
def browser() -> Generator[Browser]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get('CHROMIUM_PATH'),
            # Draw the 3D view without a GPU
            args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-proxy-server'],
        )
        yield browser
        browser.close()


def open_app(browser: Browser, url: str) -> Page:
    """The app in a browser of its own, with its start graph drawn."""
    page = browser.new_context(viewport={'width': 1400, 'height': 800}).new_page()
    with page.expect_response('**/vtk-wasm.tgz', timeout=60_000) as response:
        page.goto(url)
    assert response.value.ok
    page.locator('.graph-node').first.wait_for()
    return page


def is_same_view(first: Page, second: Page) -> bool:
    """Whether two browsers show the same in their 3D views."""
    screenshots = [page.locator('.viewport').screenshot() for page in (first, second)]
    return screenshots[0] == screenshots[1]


def wait_until(is_met_func: Callable[[], bool], message: str) -> None:
    deadline = time.monotonic() + 30
    while not is_met_func():
        assert time.monotonic() < deadline, message
        time.sleep(1)


def test_each_browser_has_its_own_graph_and_3d_view(app_url: str, browser: Browser):
    first, second = (open_app(browser=browser, url=app_url) for _ in range(2))
    first.wait_for_timeout(5000)
    wait_until(
        is_met_func=lambda: is_same_view(first=first, second=second),
        message='the browsers start with different views',
    )
    num_nodes = second.locator('.graph-node').count()

    first.locator('.graph-node__name', has_text='vtkRotationalExtrusionFilter').click()
    first.keyboard.press('Delete')
    # The tower leaves one view only; without a working 3D view, both would stay empty
    wait_until(
        is_met_func=lambda: not is_same_view(first=first, second=second),
        message='the 3D view did not change',
    )
    assert first.locator('.graph-node').count() == num_nodes - 1
    assert second.locator('.graph-node').count() == num_nodes


def test_reload_goes_on_with_the_graph(app_url: str, browser: Browser):
    """Each page load gets a new process, so the graph has to come from the browser."""
    page = open_app(browser=browser, url=app_url)
    num_nodes = page.locator('.graph-node').count()
    page.locator('.graph-node__name', has_text='vtkRotationalExtrusionFilter').click()
    page.keyboard.press('Delete')
    page.wait_for_function("localStorage.getItem('protomantis.graph') !== null")
    page.reload()
    wait_until(
        is_met_func=lambda: page.locator('.graph-node').count() == num_nodes - 1,
        message='the graph did not come back',
    )


def test_mounted_components_are_in_the_library(app_url: str, browser: Browser):
    page = open_app(browser=browser, url=app_url)
    page.get_by_placeholder('Search components').fill('Mounted')
    page.locator('.component-row', has_text='Mounted component').wait_for()


def test_double_click_selects_a_value_and_searches_on_the_empty_canvas(
    app_url: str, browser: Browser
):
    page = open_app(browser=browser, url=app_url)
    search = page.locator('.canvas-search')
    value = page.locator('.graph-node').get_by_label('Radius', exact=True)
    # Negative, as the browser by itself selects only the digits
    value.fill('-1.5')
    value.press('Enter')
    value.dblclick()
    assert page.evaluate('window.getSelection().toString()') == '-1.5'
    assert search.count() == 0

    page.locator('.graph-canvas').dblclick(position={'x': 20, 'y': 20})
    search.wait_for()


def test_page_opens_on_the_splash_in_the_accent_of_the_settings(app_url: str, browser: Browser):
    page = browser.new_page()
    # Without the client, the splash stays
    page.route('**/assets/*.js', lambda route: route.abort())
    page.goto(app_url)
    color = page.locator('.splash').evaluate(
        "element => getComputedStyle(element).getPropertyValue('--logo-shade-0')"
    )
    assert color.strip() == ACCENTS['lime'].bright
