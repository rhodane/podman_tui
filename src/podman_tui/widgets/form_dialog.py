"""Base form dialog for creating and editing resources."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Input, Label


class FormField(Vertical):
    """A labeled form field."""

    DEFAULT_CSS = """
    FormField {
        height: auto;
        margin-bottom: 1;
    }

    FormField Label {
        margin-bottom: 0;
        color: $text;
        text-style: bold;
    }

    FormField .field-help {
        color: $text-muted;
        text-style: italic;
        margin-bottom: 0;
    }

    FormField Input {
        width: 100%;
    }
    """

    def __init__(
        self,
        label: str,
        field_id: str,
        *,
        placeholder: str = "",
        help_text: str = "",
        required: bool = False,
        default: str = "",
    ) -> None:
        super().__init__()
        self._label = label
        self._field_id = field_id
        self._placeholder = placeholder
        self._help_text = help_text
        self._required = required
        self._default = default

    def compose(self) -> ComposeResult:
        label_text = self._label
        if self._required:
            label_text += " *"
        yield Label(label_text)
        if self._help_text:
            yield Label(self._help_text, classes="field-help")
        yield Input(
            placeholder=self._placeholder,
            value=self._default,
            id=self._field_id,
        )

    @property
    def value(self) -> str:
        return self.query_one(Input).value


class FormDialog(ModalScreen[dict[str, str] | None]):
    """Base modal form dialog.

    Returns a dict of field_id -> value on submit, or None on cancel.
    Subclasses should override `compose_fields()` to yield FormField instances.
    """

    DEFAULT_CSS = """
    FormDialog {
        align: center middle;
    }

    FormDialog #form-container {
        width: 70;
        max-height: 85%;
        background: $surface;
        border: thick $border;
        padding: 1 2;
    }

    FormDialog #form-title {
        text-style: bold;
        margin-bottom: 1;
        text-align: center;
    }

    FormDialog #form-error {
        color: $error;
        margin-bottom: 1;
        display: none;
    }

    FormDialog #form-fields {
        height: auto;
        max-height: 60%;
    }

    FormDialog #form-buttons {
        height: 3;
        align: right middle;
        margin-top: 1;
    }

    FormDialog Button {
        margin-left: 1;
    }
    """

    def __init__(self, title: str) -> None:
        super().__init__()
        self._title = title

    def compose(self) -> ComposeResult:
        with Vertical(id="form-container"):
            yield Label(self._title, id="form-title")
            yield Label("", id="form-error")
            with VerticalScroll(id="form-fields"):
                yield from self.compose_fields()
            with Horizontal(id="form-buttons"):
                yield Button("Cancel", variant="default", id="form-cancel")
                yield Button("Create", variant="primary", id="form-submit")

    def compose_fields(self) -> ComposeResult:
        """Override in subclasses to yield form fields."""
        return
        yield  # Make this a generator

    def get_field_values(self) -> dict[str, str]:
        """Collect all FormField values into a dict."""
        result: dict[str, str] = {}
        for field in self.query(FormField):
            result[field._field_id] = field.value
        # Also collect any Checkbox values
        for checkbox in self.query(Checkbox):
            if checkbox.id:
                result[checkbox.id] = str(checkbox.value)
        return result

    def validate(self, values: dict[str, str]) -> str | None:
        """Override to add validation. Return error message or None."""
        return None

    def show_error(self, message: str) -> None:
        error_label = self.query_one("#form-error", Label)
        error_label.update(message)
        error_label.display = True

    def hide_error(self) -> None:
        error_label = self.query_one("#form-error", Label)
        error_label.display = False

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "form-cancel":
            self.dismiss(None)
        elif event.button.id == "form-submit":
            values = self.get_field_values()
            error = self.validate(values)
            if error:
                self.show_error(error)
            else:
                self.hide_error()
                self.dismiss(values)

    def key_escape(self) -> None:
        self.dismiss(None)
