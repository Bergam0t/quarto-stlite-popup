# stlite-popup

A Quarto extension for revealjs presentations: a **Try it** button on a slide
opens a Streamlit app in a window over the slides. You can show the app's code,
change it and run it again, then dismiss the window and carry on presenting.
Streamlit runs in the browser with [stlite](https://github.com/whitphx/stlite),
so there is no server to set up.

It is a sister to [pyodide-popup](https://github.com/Bergam0t/quarto-pyodide-popup),
which does the same for plain Python.

## Install

### 1. Add the extension to your project

Either run this in your project's folder:

```bash
quarto add Bergam0t/quarto-stlite-popup
```

or copy `_extensions/stlite-popup` into your project's `_extensions` folder.

### 2. Add the filter to your deck

```yaml
filters:
  - stlite-popup
```

## Using it

Add the `.stlite-try` class to a Python code block holding a whole app, as
`streamlit run` would see it:

````markdown
```{.python .stlite-try}
import streamlit as st

left, right = st.columns(2)
with left:
    st.slider("Arrivals per hour", 1, 20, 5)
with right:
    st.number_input("Number of nurses", 1, 10, 2)
```
````

The slide shows only the button. This lets you keep a short, highlighted extract
on the slide and put the full app behind the button. Quarto's include shortcode
helps here:

````markdown
```{.python .stlite-try}
{{< include code/full_app.py >}}
```
````

Add `show-code="true"` to show the block's code on the slide too, above its
button.

### In the window

The window opens with the app at full width.

| Do this | To |
|---|---|
| **Edit code** | show the code beside the app, to change it |
| Drag the line between the code and the app | give either more room. Double-click it to go back. With it selected, the arrow keys move it too |
| **▶ Run app**, Ctrl+Enter or Shift+Enter | run the changed code. Widgets keep their values, as when you save a file in Streamlit |
| **Restart app** | run the app again from the start, with every widget back to its default |
| **Reset to original** | put back the slide's code |
| **−** / **+** | zoom the app, for a projector |
| **A−** / **A+** | change the size of the code |
| Esc, ✕, or click outside | close |

Each button remembers your changes to its code until you reset it or reload the
deck. The zoom, the size of the code and where you put the line between the code
and the app are kept in the browser, so they are the same next time.

Errors show in the app, as in Streamlit. Code with a syntax error isn't run: the
app shows the error instead, so you can fix it and run it again. Streamlit itself
would show it in a dialog that takes the keyboard away from the code.

An app stuck in a loop that never ends is noticed when you next run code. The
status then says **Not responding**, and **Restart app** starts Python again.
Code that imports a module no earlier code imported is given longer, because
stlite may first be downloading its package.

### The scratchpad

Press **Z**, or choose **Streamlit scratchpad** in the Tools menu, to open an
app of your own: for trying something out that no slide has a button for. It
opens with its code showing, starting from a small example. Your code is kept in
the browser, so it is still there when you reload the deck. **Start again** puts
back the example.

The scratchpad shares the one app with the buttons, like another button would.

### Warming up before you present

Starting Python takes a while, so you may want it running before your audience
arrives. Put a warm-up button on a slide you show early, such as a welcome
slide:

```markdown
[Warm up Streamlit]{.stlite-warmup}
```

or as a block of its own:

```markdown
::: {.stlite-warmup}
:::
```

Pressing it starts Python in the background, without opening the window. The
button shows how that is going (**Starting Streamlit…**, then **Streamlit
ready**), and once it's ready, pressing it again opens the scratchpad. It starts
with the deck's first app, as `preload: idle` does, so that the packages it
imports are downloaded too.

Give the button other text by changing what's inside the brackets. Outside
revealjs it is left out.

### One app for every button

The first button you press starts stlite, which downloads Python, Streamlit and
your packages. This takes 20 seconds or so. Every button after that runs in the
same app, swapping in its own code, so it opens in well under a second. Open one
before you present, or use `preload: idle`, which starts the deck's first app
in the background so its packages are downloaded before anyone presses a button.

Closing the window leaves the app running, so reopening the same button finds it
as you left it. Opening another button's app clears the widgets' values.

### Streamlit columns and narrow windows

Streamlit puts columns one under another when the app is narrower than 640
pixels. With the code shown, the app starts with about 60% of the window, which
may be narrower than that on a small screen or when zoomed in. The window says
so. Drag the line between the code and the app to give the app more room, or hide
the code to give it the full width again.

### Your own modules and data files

List them under `files`, relative to the deck. Each is put beside the app under
its own name, so `code/model.py` can be imported with `import model`:

```yaml
stlite-popup:
  files:
    - code/model.py
    - path: data/arrivals.csv
      as: data/arrivals.csv
```

Give `path` and `as` to put a file somewhere else. The files are written into
the deck's HTML when it renders, so render again after changing one, don't list
anything private, and keep them small (there is a warning above 5 MB).

### Packages

List packages from PyPI under `requirements`. They are installed when stlite
starts:

```yaml
stlite-popup:
  requirements: [simpy==4.1.2, sim-tools==1.3.0]
```

Packages that ship with Pyodide (numpy, pandas, plotly and so on) are loaded when
the app imports them. Anything else must be pure Python or built for Pyodide.

## Options

### Button options

| Add to the code block | Default | What it does |
|---|---|---|
| `.stlite-try` | | adds the button (needed for those below) |
| `show-code="true"` | `"false"` | shows the code on the slide, above the button |
| `open-code="true"` | as last time | opens the window with the code beside the app (`"false"`: with it hidden) |
| `label="Run this"` | `"Try it"` | changes the button's text |
| `title="My app"` | "Try it: " and the slide's heading | the window's title |

### Deck options

```yaml
stlite-popup:
  requirements: [simpy]
  files: [code/model.py]
  app-zoom: 1.25
```

| Option | Default | What it does |
|---|---|---|
| `stlite-version` | `"1.12.2"` | the release of `@stlite/browser` to load, which sets the Streamlit version (1.12.2 has Streamlit 1.65) |
| `requirements` | `[]` | packages to install when stlite starts |
| `files` | `[]` | modules and data files for the app, put beside it |
| `preload` | `false` | `idle` starts stlite in the background, with the first button's app, once the deck is ready |
| `key` | `z` | letter or digit that opens the scratchpad |
| `menu` | `true` | adds **Streamlit scratchpad** to the Tools menu |
| `app-zoom` | `1` | the app's zoom, from 0.5 to 3, until you press − or + |
| `font-size` | `18` | the code's size in pixels, until you press A− or A+ |

### Styling

The button and the window are styled like pyodide-popup's, with variables named
`--sp-*` instead of `--pp-*`. For example, in a stylesheet given to the deck with
`css: custom.css`:

```css
.stlite-popup {
  --sp-surface: #E8DEC4;
  --sp-drawer-width: 45%;  /* the code's starting share of the width */
}

.reveal button.stlite-popup-try {
  color: #ff4b4b;
}
```

The full list is at the top of `_extensions/stlite-popup/stlite-popup.css`. The
window has the class `is-scratchpad` while it shows the scratchpad.

A warm-up button has the class `stlite-popup-warmup`, and a `data-state` of
`none`, `starting`, `loading`, `ready`, `busy` or `failed`. Its colours when
ready and failed are `--sp-warmup-ready` and `--sp-warmup-failed`, which you can set on `.reveal`.

### Changing the key

**Z** is the default. To use another letter or digit, set `key`:

```yaml
stlite-popup:
  key: "u"
```

You might need to, because Reveal keeps one action for each key. If another
extension uses the same key, only one of them works, and no warning is shown.
Press **?** to check: if this extension is missing from the list, another one
has taken its key.

Keys already in use:

| From | Keys |
|---|---|
| Reveal | N, P, H, J, K, L, O, B, V, `.`, F, S (speaker view), G (jump to slide), A (only with auto-slide), ?, Space, Esc |
| Quarto | M (menu), E (PDF export), R (scroll view); with chalkboard also C, B, D, X, Y, Del |
| Plugins | Q (pointer); a11y: A (menu, which can be moved), T (transcript), P (pointer, when on), + - 0 |
| These extensions | fragment-toggle W, pyodide-popup Y, stlite-popup Z |
| Free | I, U, and the digits 1 to 9 |

## Good to know

- It needs an internet connection: stlite and Pyodide come from jsDelivr. The
  editor comes with the extension.
- The app runs in an iframe, so Streamlit's styles don't reach your slides.
- Each running stlite app uses a few hundred MB of memory. This extension never
  runs more than one.
- Nothing starts in the print view or the speaker view's previews.
- To rerun the app, the extension calls private parts of Streamlit (the same
  steps as `runOnSave`). If a future Streamlit changes them, the app restarts
  instead, which is slower but still works.

## Test deck

[Try it in your browser](https://sammirosser.com/quarto-stlite-popup/), or preview it locally:

`quarto preview example-revealjs.qmd`

The deck uses my house style, and [show-code](https://github.com/bergam0t/quarto-show-code)
for a **View code** button that shows the markdown behind each slide. Neither is
committed here. Install them first with

```bash
quarto add bergam0t/quarto-sammi-brand
quarto add bergam0t/quarto-show-code
```

## Developing

The tests render small decks and drive them in a browser. They need Quarto and an
internet connection:

```bash
pip install -r tests/requirements.txt
playwright install chromium
pytest tests
```

The tests in `tests/test_app.py` start real apps, so they take a minute or so.

The editor, `codemirror.js`, is built from exact versions in `tools/`. Node is
needed only to change them:

```bash
cd tools
npm ci
npm run build
```

## Acknowledgements

- [stlite](https://github.com/whitphx/stlite) (Apache-2.0), by Yuichiro
  Tachibana (Tsuchiya), which runs Streamlit in the browser. This extension uses stlite
  directly: it loads the `@stlite/browser` package from jsDelivr and starts the
  app with its `mount()` API. Rerunning edited code in place calls `writeFile()`
  and `runPython()` on the app that `mount()` returns.
- [quarto-stlite](https://github.com/whitphx/quarto-stlite), also by Yuichiro
  Tachibana, which embeds stlite apps in Quarto documents. This extension
  doesn't use its code, and works differently. quarto-stlite turns each
  `{stlite-python}` block into an iframe of its own, pointing at
  [share.stlite.net](https://share.stlite.net) with the app's code in the URL, so
  each app runs on the page in its own copy of Pyodide. stlite-popup runs one
  copy of stlite, inside an iframe it builds itself, and shares it between every
  button. It shows the app only when asked, lets you edit the code beside the
  app, and runs the edited code without starting again. The two work side by
  side in one deck.
- [pyodide-popup](https://github.com/Bergam0t/quarto-pyodide-popup), the sister
  extension for plain Python. stlite-popup's buttons, window, editor, keyboard
  handling and tests are adapted from it.
- [Pyodide](https://pyodide.org) (MPL-2.0), which runs Python in the browser.
- [CodeMirror](https://codemirror.net) (MIT), the code editor.

CodeMirror is bundled with this extension, and the licences of its packages are
in `codemirror.LICENSE.txt`. stlite and Pyodide are loaded from jsDelivr when
the deck runs.

## Generative AI use disclosure and policy

This extension has been written by Claude (Opus 5.5).

Unlike my core repositories, where all AI-generated code is reviewed, this is just a small helper for slide generation. I have not reviewed all AI-generated code in this instance, but have tested the resulting extension in my own projects.

We are happy to accept AI-supported contributions to this extension, but reserve the right to reject pull requests which are not felt to add value to the project.

### A note about AI usage from Sammi

I've been coding for over ten years, love the act of coding, and have significant concerns about the ethics and environmental impact of AI. However, I can't deny its utility as a solo maintainer when it comes to making all the features I want to include in my projects a reality. I hope you find these projects useful enough to help offset some of the downsides of AI, and will use them to help do some good in the world, or at least use them to claw back some of your time so you can spend more of it enjoying being human. For my part, I will continue to use AI critically and carefully, and I will try to make environmentally-conscious choices in my personal life to help balance the scales.
