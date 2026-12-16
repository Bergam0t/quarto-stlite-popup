"""Browser tests: render small decks with Quarto and drive them with Playwright.

Streamlit really runs, so the tests that start an app need an internet
connection (stlite and Pyodide come from a CDN). One browser context is shared
by all tests, so that they are only downloaded once; each test gets its own page
and empty localStorage.
"""

import functools
import shutil
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent

# For anything that waits on the app, which has to be downloaded the first time
APP_TIMEOUT = 180_000

expect.set_options(timeout=10_000)


class Site:
    """A folder holding rendered decks, served over HTTP."""

    def __init__(self, root, url):
        self.root = root
        self.url = url

    def render(self, name, body, options="", files=None, to="revealjs", check=True):
        """Render a deck and return (path to the HTML, what Quarto printed).

        `options` is the YAML under `stlite-popup:`, and `files` maps paths
        beside the deck to their contents.
        """
        folder = self.root / name
        folder.mkdir(exist_ok=True)
        shutil.copytree(ROOT / "_extensions", folder / "_extensions", dirs_exist_ok=True)
        for path, content in (files or {}).items():
            target = folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content.encode() if isinstance(content, str) else content)

        header = ["---", "title: Test", f"format: {to}", "filters: [stlite-popup]"]
        if options:
            header.append("stlite-popup:")
            header += ["  " + line for line in options.strip().splitlines()]
        header.append("---")
        (folder / "deck.qmd").write_text("\n".join(header) + "\n\n" + body, encoding="utf-8")

        result = subprocess.run(
            [shutil.which("quarto"), "render", "deck.qmd"],
            cwd=folder,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if check and result.returncode:
            pytest.fail(result.stderr)
        return folder / "deck.html", result.stdout + result.stderr

    def address(self, path):
        return self.url + path.relative_to(self.root).as_posix()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def site(tmp_path_factory):
    root = tmp_path_factory.mktemp("site")
    handler = functools.partial(QuietHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield Site(root, f"http://127.0.0.1:{server.server_port}/")
    server.shutdown()


@pytest.fixture(scope="session")
def context():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        yield context
        browser.close()


class Deck:
    """One open deck."""

    def __init__(self, page):
        self.page = page
        self.window = page.locator(".stlite-popup")
        self.title = page.locator(".sp-title")
        self.status = page.locator(".sp-status")
        self.editor = page.locator(".sp-editor .cm-content")
        self.drawer = page.locator(".sp-drawer")
        self.divider = page.locator(".sp-divider")
        self.narrow = page.locator(".sp-narrow")
        self.loading = page.locator(".sp-loading")
        self.app = page.frame_locator(".sp-frame")

    def open(self, address):
        self.page.goto(address)
        self.page.wait_for_function("window.Reveal && window.Reveal.isReady()")

    def close(self):
        self.page.keyboard.press("Escape")
        expect(self.window).to_be_hidden()

    def button(self, name):
        return self.page.locator(".sp-header, .sp-toolbar").get_by_role("button", name=name, exact=True)

    def try_it(self, slide, label="Try it"):
        """Click a button on a slide, counting slides from 1 after the title."""
        self.page.evaluate("h => window.Reveal.slide(h)", slide)
        self.page.locator(".reveal section.present").get_by_role("button", name=label).click()
        expect(self.window).to_be_visible()

    def edit(self):
        if self.button("Edit code").count():
            self.button("Edit code").click()
        expect(self.editor).to_be_visible()

    def run(self, code):
        """Replace the code in the editor and run it."""
        self.edit()
        self.editor.fill(code)
        self.editor.press("Control+Enter")

    def ready(self):
        expect(self.status).to_have_text("Ready", timeout=APP_TIMEOUT)

    def shows(self, text, timeout=APP_TIMEOUT):
        """Until the app shows this text."""
        expect(self.app.get_by_text(text).first).to_be_visible(timeout=timeout)


@pytest.fixture
def deck(context, site):
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    deck = Deck(page)
    yield deck
    page.goto(site.url)
    page.evaluate("window.localStorage.clear()")
    page.close()
    assert not errors, errors
