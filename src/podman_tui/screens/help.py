"""Help screen showing keyboard shortcuts."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Label

HELP_TEXT = """\
[bold]podman-tui Keyboard Shortcuts[/bold]

[bold underline]Global[/bold underline]
  Ctrl+Q         Quit
  F1             This help screen
  F2             About / license info
  F5             Refresh current view
  Tab            Cycle focus (sidebar / content / panel)
  Ctrl+L         Toggle bottom panel
  Ctrl+F         Fullscreen bottom panel

[bold underline]Navigation[/bold underline]
  Up/Down        Navigate list items / sidebar
  Enter          Select / confirm / open detail
  Escape         Cancel / close dialog / close panel

[bold underline]Resource Lists[/bold underline]
  F3             Search / filter (type to filter, Escape to clear)
  F4             Inspect selected resource
  F7             Create new resource
  F8             Remove selected resource

[bold underline]Containers[/bold underline]
  S              Start container
  T              Stop container
  R              Restart container
  P              Pause container
  U              Unpause container
  L              View logs (streaming, with follow/search)
  X              Exec into container
  I              View live stats (CPU, memory, I/O)

[bold underline]Images[/bold underline]
  D              Pull (download) image
  B              Build image from Containerfile
  T              Tag image
  P              Push image to registry
  H              View layer history

[bold underline]Pods[/bold underline]
  S              Start pod
  T              Stop pod
  R              Restart pod

[bold underline]System[/bold underline]
  P              Prune unused resources

[bold underline]Bottom Panel (Logs/Exec)[/bold underline]
  F              Toggle follow mode (auto-scroll)
  T              Toggle timestamps
  Ctrl+S         Search within logs
  C              Clear log output
  Ctrl+D         Close exec session
"""


class HelpScreen(ModalScreen[None]):
    """Modal help screen showing all keyboard shortcuts."""

    DEFAULT_CSS = """
    HelpScreen {
        align: center middle;
    }

    HelpScreen #help-container {
        width: 72;
        max-height: 85%;
        background: $surface;
        border: thick $border;
        padding: 1 2;
    }

    HelpScreen #help-scroll {
        height: 1fr;
    }

    HelpScreen #help-text {
        padding: 0 1;
    }

    HelpScreen #help-close-bar {
        height: 3;
        align: center middle;
    }
    """

    def compose(self) -> ComposeResult:
        from textual.containers import Horizontal

        with VerticalScroll(id="help-container"):
            yield Label(HELP_TEXT, id="help-text", markup=True)
            with Horizontal(id="help-close-bar"):
                yield Button("Close", variant="primary", id="help-close")

    def on_mount(self) -> None:
        self.query_one("#help-close").focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "help-close":
            self.dismiss(None)

    def key_escape(self) -> None:
        self.dismiss(None)

    def key_f1(self) -> None:
        self.dismiss(None)
