"""What the filter writes into the deck: buttons, code and options."""

import base64

import pytest
from playwright.sync_api import expect

BODY = """
## Hidden code

```{.python .stlite-try}
import streamlit as st
st.write("hidden")
```

## Shown code

```{.python .stlite-try show-code="true" open-code="true" label="Run this app" title="My app"}
import streamlit as st
st.write("shown")
```

## Plain code

```{.python}
print("not a button")
```
"""


@pytest.fixture(scope="module")
def address(site):
    path, _ = site.render("render", BODY)
    return site.address(path)


def test_button_without_code(deck, address):
    deck.open(address)
    deck.page.evaluate("window.Reveal.slide(1)")
    slide = deck.page.locator(".reveal section.present")
    expect(slide.get_by_role("button", name="Try it")).to_be_visible()
    expect(slide.locator("pre")).to_have_count(0)


def test_button_with_code(deck, address):
    deck.open(address)
    deck.page.evaluate("window.Reveal.slide(2)")
    slide = deck.page.locator(".reveal section.present")
    expect(slide.get_by_role("button", name="Run this app")).to_be_visible()
    expect(slide.locator("pre code")).to_contain_text('st.write("shown")')


def test_snippets_are_stored(deck, address):
    deck.open(address)
    first = deck.page.evaluate("JSON.parse(document.getElementById('stlite-popup-snippet-1').textContent)")
    second = deck.page.evaluate("JSON.parse(document.getElementById('stlite-popup-snippet-2').textContent)")
    assert first["code"] == 'import streamlit as st\nst.write("hidden")'
    assert "title" not in first or first["title"] is None
    assert "openCode" not in first
    assert second["title"] == "My app"
    assert second["openCode"] is True


def test_plain_code_has_no_button(deck, address):
    deck.open(address)
    deck.page.evaluate("window.Reveal.slide(3)")
    expect(deck.page.locator(".reveal section.present .stlite-popup-try")).to_have_count(0)


def test_nothing_starts_until_a_button_is_pressed(deck, address):
    deck.open(address)
    expect(deck.page.locator(".sp-frame")).to_have_count(0)


def test_other_formats_keep_the_code(site):
    path, _ = site.render("html-format", BODY, to="html")
    html = path.read_text(encoding="utf-8")
    assert "st.write(<span class=\"st\">\"hidden\"</span>)" in html
    assert "stlite-popup-try" not in html
    assert "StlitePopupConfig" not in html


def config(deck, address):
    deck.open(address)
    return deck.page.evaluate("window.StlitePopupConfig")


def test_defaults(deck, site):
    path, _ = site.render("defaults", BODY)
    found = config(deck, site.address(path))
    assert found == {"stliteVersion": "1.12.2", "preload": False, "key": "z", "menu": True, "fontSize": 18, "appZoom": 1}


def test_options(deck, site):
    options = """
stlite-version: "1.11.0"
requirements: [simpy==4.1.2, pandas]
preload: idle
key: Q
menu: false
font-size: 22px
app-zoom: 1.25
"""
    path, _ = site.render("options", BODY, options=options)
    found = config(deck, site.address(path))
    assert found["stliteVersion"] == "1.11.0"
    assert found["requirements"] == ["simpy==4.1.2", "pandas"]
    assert found["preload"] is True
    assert found["key"] == "q"
    assert found["menu"] is False
    assert found["fontSize"] == 22
    assert found["appZoom"] == 1.25


def test_bad_options_warn_and_keep_defaults(deck, site):
    options = """
stlite-version: "1.0; drop"
key: ctrl+t
font-size: big
app-zoom: 10
"""
    path, output = site.render("bad-options", BODY, options=options)
    found = config(deck, site.address(path))
    assert found["stliteVersion"] == "1.12.2"
    assert found["key"] == "z"
    assert found["fontSize"] == 18
    assert found["appZoom"] == 1
    assert "stlite-version looks wrong" in output
    assert "key must be a single letter or digit" in output
    assert "font-size must be a number" in output
    assert "app-zoom must be a number" in output


def decoded(found):
    return {file["path"]: base64.b64decode(file["content"]).decode() for file in found.get("files", [])}


def test_files_go_beside_the_app(deck, site):
    options = """
files:
  - code/model.py
  - path: data/arrivals.csv
    as: data/arrivals.csv
  - path: code/__init__.py
    as: helpers/__init__.py
  - ../shared/outside.py
"""
    files = {
        "code/model.py": "X = 1\n",
        "data/arrivals.csv": "a,b\n1,2\n",
        "code/__init__.py": "",
        "../shared/outside.py": "Y = 2\n",
    }
    path, _ = site.render("files", BODY, options=options, files=files)
    found = decoded(config(deck, site.address(path)))
    assert found == {
        "model.py": "X = 1\n",
        "data/arrivals.csv": "a,b\n1,2\n",
        "helpers/__init__.py": "",
        "outside.py": "Y = 2\n",
    }


def test_bad_files_warn(deck, site):
    options = """
files:
  - missing.py
  - /absolute.py
  - path: app_code.py
    as: app.py
  - path: model.py
    as: ../model.py
  - model.py
  - other/model.py
"""
    files = {"model.py": "A = 1\n", "app_code.py": "", "other/model.py": "B = 2\n"}
    path, output = site.render("bad-files", BODY, options=options, files=files)
    found = decoded(config(deck, site.address(path)))
    assert found == {"model.py": "A = 1\n"}
    assert "could not read the file missing.py" in output
    assert "relative to the deck, leaving out /absolute.py" in output
    assert "app.py is the app itself" in output
    assert "`as` must be a path inside the app's folder" in output
    assert "two files would both be model.py" in output


WARMUP_BODY = """
## Inline

Before the class [Warm up Streamlit]{.stlite-warmup} starts.

## Block

::: {.stlite-warmup}
:::

## Labelled

::: {.stlite-warmup}
Get Python going
:::
"""


def test_warmup_buttons(deck, site):
    path, _ = site.render("warmup", WARMUP_BODY)
    deck.open(site.address(path))
    buttons = deck.page.locator("button.stlite-popup-warmup")
    expect(buttons).to_have_text(["Warm up Streamlit", "Warm up Streamlit", "Get Python going"])
    # Nothing starts until one is pressed
    expect(deck.page.locator(".sp-frame")).to_have_count(0)


def test_warmup_left_out_of_other_formats(site):
    path, _ = site.render("warmup-html", WARMUP_BODY, to="html")
    html = path.read_text(encoding="utf-8")
    assert "Before the class" in html
    assert "Warm up Streamlit" not in html
    assert "Get Python going" not in html
