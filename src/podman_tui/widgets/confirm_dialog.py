"""Confirmation dialog for destructive actions."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Label


class ConfirmDialog(ModalScreen[bool]):
    """A modal confirmation dialog.

    Returns True if confirmed, False if cancelled.
    """

    DEFAULT_CSS = """
    ConfirmDialog {
        align: center middle;
    }

    ConfirmDialog #dialog-container {
        width: 60;
        height: auto;
        max-height: 20;
        background: $surface;
        border: thick $border;
        padding: 1 2;
    }

    ConfirmDialog #dialog-title {
        text-style: bold;
        margin-bottom: 1;
    }

    ConfirmDialog #dialog-message {
        margin-bottom: 1;
    }

    ConfirmDialog #dialog-buttons {
        height: 3;
        align: right middle;
    }

    ConfirmDialog Button {
        margin-left: 1;
    }
    """

    def __init__(
        self,
        title: str,
        message: str,
        *,
        force_option: bool = False,
        force_label: str = "Force",
    ) -> None:
        super().__init__()
        self._title = title
        self._message = message
        self._force_option = force_option
        self._force_label = force_label
        self.force_checked = False

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog-container"):
            yield Label(self._title, id="dialog-title")
            yield Label(self._message, id="dialog-message")
            if self._force_option:
                yield Checkbox(self._force_label, id="force-checkbox")
            with Horizontal(id="dialog-buttons"):
                yield Button("Cancel", variant="default", id="cancel-btn")
                yield Button("Confirm", variant="error", id="confirm-btn")

    def on_mount(self) -> None:
        # Focus Cancel by default (safe default)
        self.query_one("#cancel-btn").focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm-btn":
            if self._force_option:
                checkbox = self.query_one("#force-checkbox", Checkbox)
                self.force_checked = checkbox.value
            self.dismiss(True)
        else:
            self.dismiss(False)

    def key_escape(self) -> None:
        self.dismiss(False)
