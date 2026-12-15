// The parts of CodeMirror that stlite-popup.js uses. Built into one file in the
// extension by build.mjs, so that a new release can't change or break a deck.
import { basicSetup } from "codemirror";
import { EditorState, Prec } from "@codemirror/state";
import { EditorView, keymap } from "@codemirror/view";
import { HighlightStyle, indentUnit, syntaxHighlighting } from "@codemirror/language";
import { indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { tags } from "@lezer/highlight";

window.StlitePopupCodeMirror = {
  basicSetup,
  EditorState,
  Prec,
  EditorView,
  keymap,
  HighlightStyle,
  indentUnit,
  indentWithTab,
  syntaxHighlighting,
  python,
  tags
};
