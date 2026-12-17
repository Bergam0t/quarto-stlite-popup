"""The app itself. Slow: each test starts stlite in a new page."""

import pytest
from playwright.sync_api import expect

from conftest import APP_TIMEOUT

COUNTER = """import streamlit as st
from helper import GREETING
n = st.slider("n", 0, 10, 3, key="n")
st.write(f"{GREETING} one, n is {n}")
"""

BODY = f"""
## Counter

```{{.python .stlite-try}}
{COUNTER}```

## Other

```{{.python .stlite-try}}
import streamlit as st
st.write("the other app")
```
"""

OPTIONS = """
files:
  - path: code/helper.py
    as: helper.py
"""

FILES = {"code/helper.py": 'GREETING = "Hello from"\n'}


@pytest.fixture(scope="module")
def address(site):
    path, _ = site.render("app", BODY, options=OPTIONS, files=FILES)
    return site.address(path)


def move_slider(deck, steps):
    deck.app.get_by_role("slider").focus()
    for _ in range(steps):
        deck.page.keyboard.press("ArrowRight")


def test_edit_run_restart_and_reset(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.shows("Hello from one, n is 3")
    deck.ready()
    expect(deck.loading).to_be_hidden()

    move_slider(deck, 2)
    deck.shows("n is 5")

    # Running changed code keeps the widgets' values
    deck.run(COUNTER.replace("one, n", "two, n"))
    deck.shows("Hello from two, n is 5", timeout=20_000)
    deck.ready()
    # Streamlit's own prompt to rerun after a file change is turned off
    deck.page.wait_for_timeout(3000)
    expect(deck.app.get_by_text("File change")).to_have_count(0)

    # Restart: the same code, every widget back to its default
    deck.button("Restart app").click()
    deck.shows("Hello from two, n is 3", timeout=20_000)

    # Reset: the slide's own code again
    deck.button("Reset to original").click()
    deck.shows("Hello from one, n is 3", timeout=20_000)
    expect(deck.editor).to_contain_text("one, n is")


def test_buttons_share_the_app(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.shows("Hello from one")
    deck.ready()
    move_slider(deck, 1)
    deck.shows("n is 4")
    deck.close()

    deck.try_it(2)
    deck.shows("the other app", timeout=20_000)
    deck.close()

    # Back again: a fresh start, as this button's app was replaced
    deck.try_it(1)
    deck.shows("Hello from one, n is 3", timeout=20_000)
    # Closing and opening without another app in between leaves it alone
    move_slider(deck, 2)
    deck.shows("n is 5")
    deck.close()
    deck.try_it(1)
    deck.shows("n is 5")


def test_button_pressed_while_starting(deck, address):
    deck.open(address)
    deck.try_it(1)
    expect(deck.loading).to_be_visible()
    deck.close()
    deck.try_it(2)
    deck.shows("the other app")
    expect(deck.app.get_by_text("Hello from")).to_have_count(0)


def test_errors_show_in_the_app(deck, address):
    deck.open(address)
    deck.try_it(2)
    deck.shows("the other app")
    deck.ready()
    deck.run("import streamlit as st\nst.write('before'\n")
    deck.shows("This code has a syntax error", timeout=20_000)
    deck.shows("SyntaxError: '(' was never closed")
    # The editor keeps the keyboard, so the code can be fixed straight away
    deck.editor.click()
    deck.page.keyboard.press("Control+End")
    deck.page.keyboard.type("st.write('typed')", delay=50)
    expect(deck.editor).to_contain_text("st.write('typed')")
    deck.run("import streamlit as st\n1 / 0\n")
    deck.shows("ZeroDivisionError", timeout=20_000)


def test_stuck_app_can_be_restarted(deck, address):
    deck.open(address)
    deck.try_it(2)
    deck.shows("the other app")
    deck.ready()
    deck.run("import streamlit as st\nst.write('looping')\nwhile True:\n    pass\n")
    deck.page.wait_for_timeout(2000)
    deck.run("import streamlit as st\nst.write('after the loop')\n")
    expect(deck.status).to_have_text("Not responding: Restart app", timeout=30_000)
    deck.button("Restart app").click()
    deck.shows("after the loop", timeout=APP_TIMEOUT)
    deck.ready()


def test_slow_run_with_new_imports_is_not_stuck(deck, address):
    # A run importing a module no earlier run imported may be downloading its
    # package, so it is given longer before the app counts as not responding
    deck.open(address)
    deck.try_it(2)
    deck.shows("the other app")
    deck.ready()
    deck.run(
        "import streamlit as st\nimport time\n"
        "end = time.time() + 15\nwhile time.time() < end:\n    pass\n"
        "st.write('slow run done')\n"
    )
    deck.shows("slow run done", timeout=60_000)
    deck.ready()


@pytest.fixture(scope="module")
def preloaded(site):
    path, _ = site.render("preload", BODY, options=OPTIONS + "preload: idle\n", files=FILES)
    return site.address(path)


def test_preload_starts_the_first_app(deck, preloaded):
    deck.open(preloaded)
    # Started without a button being pressed, with the first button's code
    deck.ready()
    expect(deck.window).to_be_hidden()
    expect(deck.app.get_by_text("Hello from one, n is 3")).to_have_count(1)
    deck.try_it(2)
    deck.shows("the other app", timeout=20_000)
    deck.ready()


def test_scratchpad_runs_its_app(deck, address):
    deck.open(address)
    deck.page.evaluate("window.localStorage.clear()")
    deck.page.keyboard.press("z")
    deck.shows("Hello, world!")
    deck.ready()
    deck.run("import streamlit as st\nst.write('from the scratchpad')\n")
    deck.shows("from the scratchpad", timeout=20_000)
    deck.ready()
    # The same app as the buttons
    deck.close()
    deck.try_it(2)
    deck.shows("the other app", timeout=20_000)
    deck.close()
    deck.page.keyboard.press("z")
    deck.shows("from the scratchpad", timeout=20_000)


def test_warmup_starts_the_app_then_opens_the_scratchpad(deck, site):
    body = "## Start\n\n[Warm up Streamlit]{.stlite-warmup}\n\n" + BODY
    path, _ = site.render("warmup-app", body, options=OPTIONS, files=FILES)
    deck.open(site.address(path))
    deck.page.evaluate("window.localStorage.clear(); window.Reveal.slide(1)")
    warmup = deck.page.locator("button.stlite-popup-warmup")
    warmup.click()
    expect(warmup).to_have_text("Starting Streamlit…")
    expect(deck.window).to_be_hidden()
    expect(warmup).to_have_text("Streamlit ready: open scratchpad", timeout=APP_TIMEOUT)
    # Started with the first button's app, so its packages are loaded
    expect(deck.app.get_by_text("Hello from one, n is 3")).to_have_count(1)
    warmup.click()
    expect(deck.title).to_have_text("Streamlit scratchpad")
    deck.shows("Hello, world!", timeout=20_000)
    deck.close()
    expect(warmup).to_have_text("Streamlit ready: open scratchpad")
