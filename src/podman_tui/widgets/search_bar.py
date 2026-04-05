"""Inline search/filter bar for resource tables."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.message import Message
from textual.widget import Widget
from textual.widgets import Input, Label


class SearchBar(Widget):
    """An inline search bar that filters a resource table in real time."""

    DEFAULT_CSS = """
    SearchBar {
        height: 1;
        dock: top;
        display: none;
    }

    SearchBar.visible {
        display: block;
    }

    SearchBar Horizontal {
        height: 1;
        background: $panel;
    }

    SearchBar #search-icon {
        width: auto;
        padding: 0 1;
        color: $text;
    }

    SearchBar Input {
        width: 1fr;
    }

    SearchBar #search-match-count {
        width: auto;
        padding: 0 1;
        color: $text-muted;
    }
    """

    class FilterChanged(Message):
        """Posted when the search filter text changes."""

        def __init__(self, query: str) -> None:
            super().__init__()
            self.query = query

    class Dismissed(Message):
        """Posted when the search bar is dismissed."""

    def compose(self) -> ComposeResult:
        with Horizontal():
            yield Label("Search:", id="search-icon")
            yield Input(placeholder="Type to filter...", id="search-input")
            yield Label("", id="search-match-count")

    def show(self) -> None:
        self.add_class("visible")
        self.query_one("#search-input", Input).focus()

    def hide(self) -> None:
        self.remove_class("visible")
        inp = self.query_one("#search-input", Input)
        inp.value = ""
        self.post_message(self.FilterChanged(""))

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-input":
            self.post_message(self.FilterChanged(event.value))

    def key_escape(self) -> None:
        self.hide()
        self.post_message(self.Dismissed())

    def update_count(self, visible: int, total: int) -> None:
        label = self.query_one("#search-match-count", Label)
        if visible == total:
            label.update("")
        else:
            label.update(f"{visible}/{total}")
