"""About screen showing license and copyright information."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Label

from podman_tui import __version__

ABOUT_TEXT = f"""\
[bold]podman-tui[/bold] v{__version__}

A fast, keyboard-driven terminal UI for managing
Podman and Docker containers.

[bold underline]Copyright[/bold underline]
  Copyright (C) 2025 Beura Childs III

[bold underline]Contact[/bold underline]
  trey.childs@gmail.com
  https://gitlab.com/treychilds-public/podman_tui

[bold underline]Authors[/bold underline]
  Beura "Trey" Childs III — creator and maintainer
  Claude (Anthropic) — AI co-author

[bold underline]License[/bold underline]
  This program is free software: you can redistribute it
  and/or modify it under the terms of the GNU General
  Public License as published by the Free Software
  Foundation, either version 3 of the License, or
  (at your option) any later version.

  This program is distributed in the hope that it will be
  useful, but WITHOUT ANY WARRANTY; without even the
  implied warranty of MERCHANTABILITY or FITNESS FOR A
  PARTICULAR PURPOSE. See the GNU General Public License
  for more details.

  You should have received a copy of the GNU General
  Public License along with this program. If not, see
  https://www.gnu.org/licenses/
"""


class AboutScreen(ModalScreen[None]):
    """Modal about screen showing license and copyright information."""

    DEFAULT_CSS = """
    AboutScreen {
        align: center middle;
    }

    AboutScreen #about-container {
        width: 60;
        max-height: 85%;
        background: $surface;
        border: thick $border;
        padding: 1 2;
    }

    AboutScreen #about-scroll {
        height: 1fr;
    }

    AboutScreen #about-text {
        padding: 0 1;
    }

    AboutScreen #about-close-bar {
        height: 3;
        align: center middle;
    }
    """

    def compose(self) -> ComposeResult:
        from textual.containers import Horizontal

        with VerticalScroll(id="about-container"):
            yield Label(ABOUT_TEXT, id="about-text", markup=True)
            with Horizontal(id="about-close-bar"):
                yield Button("Close", variant="primary", id="about-close")

    def on_mount(self) -> None:
        self.query_one("#about-close").focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "about-close":
            self.dismiss(None)

    def key_escape(self) -> None:
        self.dismiss(None)

    def key_f2(self) -> None:
        self.dismiss(None)
