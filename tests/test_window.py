"""The window, without waiting for the app inside it."""

import pytest
from playwright.sync_api import expect

BODY = """
## One

```{.python .stlite-try}
import streamlit as st
st.write("one")
```

## Two

```{.python .stlite-try title="Second app"}
import streamlit as st
st.write("two")
```

## Three

Text.

## Four

```{.python .stlite-try open-code="true"}
import streamlit as st
st.write("four")
```

## Five

```{.python .stlite-try open-code="false"}
import streamlit as st
st.write("five")
```
"""


@pytest.fixture(scope="module")
def address(site):
    path, _ = site.render("window", BODY)
    return site.address(path)


def slide_number(deck):
    return deck.page.evaluate("window.Reveal.getIndices().h")


def test_button_opens_and_esc_closes(deck, address):
    deck.open(address)
    deck.try_it(1)
    expect(deck.title).to_have_text("Try it: One")
    expect(deck.loading).to_be_visible()
    deck.close()


def test_title_option(deck, address):
    deck.open(address)
    deck.try_it(2)
    expect(deck.title).to_have_text("Second app")


def test_cross_and_backdrop_close(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.button("✕").click()
    expect(deck.window).to_be_hidden()
    deck.try_it(1)
    deck.window.click(position={"x": 5, "y": 5})
    expect(deck.window).to_be_hidden()


def test_keys_do_not_move_the_slides(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.edit()
    expect(deck.editor).to_be_focused()
    for key in ["n", "Space", "ArrowRight", "ArrowDown", "PageDown"]:
        deck.page.keyboard.press(key)
    assert slide_number(deck) == 1
    deck.close()
    deck.page.keyboard.press("ArrowRight")
    assert slide_number(deck) == 2


def test_code_is_hidden_until_asked_for(deck, address):
    deck.open(address)
    deck.try_it(1)
    expect(deck.drawer).to_be_hidden()
    expect(deck.divider).to_be_hidden()
    deck.button("Edit code").click()
    expect(deck.drawer).to_be_visible()
    expect(deck.divider).to_be_visible()
    expect(deck.editor).to_contain_text('st.write("one")')
    expect(deck.button("Hide code")).to_have_attribute("aria-pressed", "true")
    deck.button("Hide code").click()
    expect(deck.drawer).to_be_hidden()
    expect(deck.divider).to_be_hidden()


def test_open_code_option(deck, address):
    deck.open(address)
    deck.try_it(4)
    expect(deck.drawer).to_be_visible()
    expect(deck.editor).to_contain_text('st.write("four")')
    expect(deck.editor).to_be_focused()
    deck.close()
    # Left out: the window keeps the code showing, as last time
    deck.try_it(1)
    expect(deck.drawer).to_be_visible()
    deck.close()
    deck.try_it(5)
    expect(deck.drawer).to_be_hidden()
    deck.close()
    deck.try_it(1)
    expect(deck.drawer).to_be_hidden()


def test_each_button_has_its_own_code(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.edit()
    deck.editor.fill("changed = True")
    deck.close()
    deck.try_it(2)
    expect(deck.editor).to_contain_text('st.write("two")')
    deck.close()
    deck.try_it(1)
    expect(deck.editor).to_have_text("changed = True")


def test_narrow_app_hint(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.edit()
    # 1280px wide: the app gets about 740px beside the code
    expect(deck.narrow).to_be_hidden()
    for _ in range(5):
        deck.button("+").click()
    expect(deck.page.locator(".sp-zoom")).to_have_text("150%")
    expect(deck.narrow).to_be_visible()
    deck.button("Hide code").click()
    expect(deck.narrow).to_be_hidden()


def drawer_width(deck):
    return deck.drawer.bounding_box()["width"]


def test_dragging_the_divider(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.edit()
    before = drawer_width(deck)
    expect(deck.narrow).to_be_hidden()

    # Across the app's iframe, which mustn't take the pointer mid-drag
    box = deck.divider.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    deck.page.mouse.move(x, y)
    deck.page.mouse.down()
    deck.page.mouse.move(x + 100, y, steps=5)
    deck.page.mouse.move(x + 200, y, steps=5)
    deck.page.mouse.up()
    assert abs(drawer_width(deck) - (before + 200)) < 3
    # The app is now under 640px wide
    expect(deck.narrow).to_be_visible()

    deck.page.reload()
    deck.page.wait_for_function("window.Reveal && window.Reveal.isReady()")
    deck.try_it(1)
    deck.edit()
    assert abs(drawer_width(deck) - (before + 200)) < 3

    deck.divider.dblclick()
    assert abs(drawer_width(deck) - before) < 3
    expect(deck.narrow).to_be_hidden()


def test_divider_keys(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.edit()
    before = drawer_width(deck)
    expect(deck.divider).to_have_attribute("aria-valuenow", "40")
    deck.divider.focus()
    expect(deck.divider).to_be_focused()
    deck.page.keyboard.press("Shift+ArrowLeft")
    expect(deck.divider).to_have_attribute("aria-valuenow", "30")
    assert drawer_width(deck) < before
    expect(deck.divider).to_be_focused()
    deck.page.keyboard.press("Home")
    expect(deck.divider).to_have_attribute("aria-valuenow", "15")
    # The keys don't reach the slides
    assert slide_number(deck) == 1


# The window focuses the editor, or itself, just after the click that opens it
# or shows the code. While the app loads that can come late, after the focus
# has moved on: it must then leave it where it is. Both steps run in one task
# here, so the focus always moves first
def test_late_focus_leaves_focus_moved_since(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.page.evaluate(
        """() => {
          document.querySelector('.sp-edit').click();
          document.querySelector('.sp-divider').focus();
        }"""
    )
    deck.page.wait_for_timeout(100)
    expect(deck.divider).to_be_focused()
    deck.close()

    # Opening it again, with the code still showing
    deck.page.evaluate(
        """() => {
          document.querySelector('.reveal section.present .stlite-popup-try').click();
          document.querySelector('.sp-button[title="Zoom the app out"]').focus();
        }"""
    )
    deck.page.wait_for_timeout(100)
    expect(deck.button("−")).to_be_focused()


def test_zoom_is_remembered(deck, address):
    deck.open(address)
    deck.try_it(1)
    deck.button("−").click()
    expect(deck.page.locator(".sp-zoom")).to_have_text("90%")
    deck.page.reload()
    deck.page.wait_for_function("window.Reveal && window.Reveal.isReady()")
    deck.try_it(1)
    expect(deck.page.locator(".sp-zoom")).to_have_text("90%")


def test_print_view_has_no_window(deck, address):
    deck.open(address + "?print-pdf")
    deck.page.locator(".stlite-popup-try").first.click()
    expect(deck.page.locator(".stlite-popup")).to_have_count(0)


def test_key_opens_the_scratchpad(deck, address):
    deck.open(address)
    deck.page.evaluate("window.localStorage.clear()")
    deck.page.keyboard.press("z")
    expect(deck.window).to_be_visible()
    expect(deck.title).to_have_text("Streamlit scratchpad")
    # Opens with the code showing, as it is for writing code
    expect(deck.drawer).to_be_visible()
    expect(deck.editor).to_contain_text('st.title("Scratchpad")')
    expect(deck.button("Start again")).to_be_visible()
    deck.close()
    deck.try_it(1)
    expect(deck.title).to_have_text("Try it: One")
    expect(deck.button("Reset to original")).to_be_visible()
    expect(deck.editor).to_contain_text('st.write("one")')


def test_tools_menu_opens_the_scratchpad(deck, address):
    deck.open(address)
    deck.page.locator(".slide-menu-button a").click()
    deck.page.locator(".slide-menu-toolbar").get_by_text("Tools").click()
    item = deck.page.locator(".stlite-popup-item a")
    expect(item).to_have_text("z Streamlit scratchpad")
    item.click()
    expect(deck.window).to_be_visible()
    expect(deck.title).to_have_text("Streamlit scratchpad")
    deck.close()
    # The keyboard is the deck's again
    deck.page.keyboard.press("ArrowRight")
    assert slide_number(deck) == 1


def test_scratchpad_code_is_kept(deck, address):
    deck.open(address)
    deck.page.evaluate("window.localStorage.clear()")
    deck.page.keyboard.press("z")
    deck.editor.fill("import streamlit as st\nst.write('kept')\n")
    deck.close()
    deck.open(address)
    deck.page.keyboard.press("z")
    expect(deck.editor).to_contain_text("st.write('kept')")
    deck.button("Start again").click()
    expect(deck.editor).to_contain_text('st.title("Scratchpad")')
    deck.close()
    deck.open(address)
    deck.page.keyboard.press("z")
    expect(deck.editor).to_contain_text('st.title("Scratchpad")')
