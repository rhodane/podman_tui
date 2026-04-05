"""Collapsible bottom panel for logs, build output, exec, and streaming content."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from collections.abc import AsyncIterator
from enum import StrEnum

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, RichLog

from podman_tui.widgets.exec_terminal import ExecTerminal
from podman_tui.widgets.log_viewer import LogViewer


class PanelMode(StrEnum):
    SIMPLE = "simple"  # Basic RichLog output (inspect JSON, etc.)
    LOGS = "logs"  # Log viewer with follow/search/timestamps
    EXEC = "exec"  # Exec terminal


class BottomPanel(Widget):
    """A collapsible drawer at the bottom of the screen for streaming output."""

    DEFAULT_CSS = """
    BottomPanel {
        dock: bottom;
        height: 0;
        background: $surface;
        border-top: thick $border;
    }

    BottomPanel.visible {
        height: 14;
    }

    BottomPanel.fullscreen {
        height: 1fr;
    }

    BottomPanel #panel-header {
        height: 1;
        background: $panel;
        color: $text;
        text-style: bold;
        padding: 0 2;
    }

    BottomPanel > #panel-simple-log {
        height: 1fr;
    }

    BottomPanel #panel-log-viewer {
        height: 1fr;
        display: none;
    }

    BottomPanel #panel-exec {
        height: 1fr;
        display: none;
    }

    BottomPanel #panel-log-viewer.active {
        display: block;
    }

    BottomPanel #panel-exec.active {
        display: block;
    }
    """

    is_visible: reactive[bool] = reactive(False)
    is_fullscreen: reactive[bool] = reactive(False)
    title: reactive[str] = reactive("Output")
    mode: reactive[PanelMode] = reactive(PanelMode.SIMPLE)

    def compose(self) -> ComposeResult:
        yield Label(self.title, id="panel-header")
        yield RichLog(highlight=True, markup=False, wrap=True, id="panel-simple-log")
        yield LogViewer(id="panel-log-viewer")

    def toggle(self) -> None:
        """Toggle panel visibility."""
        if self.is_fullscreen:
            self.is_fullscreen = False
        self.is_visible = not self.is_visible
        self._update_classes()

    def toggle_fullscreen(self) -> None:
        """Toggle between normal and fullscreen."""
        if not self.is_visible:
            self.is_visible = True
        self.is_fullscreen = not self.is_fullscreen
        self._update_classes()

    def show(self, title: str = "Output") -> None:
        """Show the panel in simple mode with a given title."""
        self._set_mode(PanelMode.SIMPLE)
        self.title = title
        self.query_one("#panel-header", Label).update(title)
        self.is_visible = True
        self._update_classes()

    def show_logs(
        self,
        title: str,
        log_iterator: AsyncIterator[str],
        *,
        parse_timestamps: bool = False,
    ) -> None:
        """Show the panel in log viewer mode with streaming logs."""
        self._set_mode(PanelMode.LOGS)
        self.title = title
        self.query_one("#panel-header", Label).update(
            f"{title}  \\[F=Follow  T=Timestamps  Ctrl+S=Search  C=Clear]"
        )
        self.is_visible = True
        self._update_classes()

        log_viewer = self.query_one("#panel-log-viewer", LogViewer)
        log_viewer.action_clear_log()
        # Use call_later to start streaming after the UI is ready
        self.call_later(log_viewer.stream_logs, log_iterator, parse_timestamps=parse_timestamps)

    def show_exec(self, container_id: str, container_name: str = "") -> None:
        """Show the panel in exec terminal mode."""
        self._set_mode(PanelMode.EXEC)
        display_name = container_name or container_id[:12]
        self.title = f"Exec: {display_name}"
        self.query_one("#panel-header", Label).update(self.title)
        self.is_visible = True
        self._update_classes()

        # Remove old exec terminal if any
        old_exec = self.query("#panel-exec")
        for widget in old_exec:
            widget.remove()

        # Mount new exec terminal
        exec_terminal = ExecTerminal(container_id, container_name=display_name, id="panel-exec")
        exec_terminal.add_class("active")
        self.mount(exec_terminal)

    def hide(self) -> None:
        """Hide the panel and stop any streaming."""
        self.is_visible = False
        self.is_fullscreen = False
        self._stop_streaming()
        self._update_classes()

    def _set_mode(self, mode: PanelMode) -> None:
        """Switch the panel content mode."""
        self._stop_streaming()
        self.mode = mode

        # Toggle visibility of content widgets
        simple_log = self.query_one("#panel-simple-log", RichLog)
        log_viewer = self.query_one("#panel-log-viewer", LogViewer)

        simple_log.display = mode == PanelMode.SIMPLE
        log_viewer.remove_class("active")

        # Remove exec terminals
        for widget in self.query("#panel-exec"):
            widget.remove()

        if mode == PanelMode.LOGS:
            log_viewer.add_class("active")

    def _stop_streaming(self) -> None:
        """Stop any active log streaming."""
        try:
            log_viewer = self.query_one("#panel-log-viewer", LogViewer)
            log_viewer.stop_streaming()
        except Exception:
            pass

    def _update_classes(self) -> None:
        self.remove_class("visible", "fullscreen")
        if self.is_fullscreen:
            self.add_class("fullscreen")
        elif self.is_visible:
            self.add_class("visible")

    def write_line(self, text: str) -> None:
        """Append a line to the simple log output."""
        if self.mode == PanelMode.SIMPLE:
            log = self.query_one("#panel-simple-log", RichLog)
            log.write(text)
        elif self.mode == PanelMode.LOGS:
            log_viewer = self.query_one("#panel-log-viewer", LogViewer)
            log_viewer.write_line(text)

    def clear(self) -> None:
        """Clear the current output."""
        if self.mode == PanelMode.SIMPLE:
            log = self.query_one("#panel-simple-log", RichLog)
            log.clear()
        elif self.mode == PanelMode.LOGS:
            log_viewer = self.query_one("#panel-log-viewer", LogViewer)
            log_viewer.action_clear_log()
