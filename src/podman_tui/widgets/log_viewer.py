"""Enhanced log viewer with follow mode, search, and timestamp toggle."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Input, Label, RichLog


class LogViewer(Widget):
    """A log viewer widget with follow mode, search, and streaming support.

    Used inside the BottomPanel for container logs and build output.
    """

    DEFAULT_CSS = """
    LogViewer {
        height: 1fr;
    }

    LogViewer #log-toolbar {
        height: 1;
        dock: top;
        background: $panel;
        padding: 0 1;
    }

    LogViewer #log-toolbar Label {
        margin-right: 2;
    }

    LogViewer #log-follow-indicator {
        color: $success;
    }

    LogViewer #log-follow-indicator.off {
        color: $text-muted;
    }

    LogViewer #log-line-count {
        color: $text-muted;
        dock: right;
    }

    LogViewer #log-search-bar {
        height: 1;
        dock: bottom;
        display: none;
    }

    LogViewer #log-search-bar.visible {
        display: block;
    }

    LogViewer #log-search-bar Input {
        width: 1fr;
    }

    LogViewer #log-search-bar #search-count {
        width: auto;
        margin-left: 1;
        color: $text-muted;
    }

    LogViewer RichLog {
        height: 1fr;
    }
    """

    BINDINGS = [
        Binding("f", "toggle_follow", "Follow", show=True),
        Binding("t", "toggle_timestamps", "Timestamps", show=True),
        Binding("ctrl+s", "search", "Search", show=True),
        Binding("c", "clear_log", "Clear", show=True),
    ]

    follow: reactive[bool] = reactive(True)
    show_timestamps: reactive[bool] = reactive(False)

    class Stopped(Message):
        """Posted when log streaming is stopped."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._lines: list[str] = []
        self._timestamps: list[str] = []
        self._stream_task: asyncio.Task[None] | None = None
        self._search_term: str = ""

    def compose(self) -> ComposeResult:
        with Horizontal(id="log-toolbar"):
            yield Label("[Follow: ON]", id="log-follow-indicator")
            yield Label("[Timestamps: OFF]", id="log-ts-indicator")
            yield Label("0 lines", id="log-line-count")
        yield RichLog(highlight=True, markup=False, wrap=True, id="log-content")
        with Horizontal(id="log-search-bar"):
            yield Input(placeholder="Search logs...", id="log-search-input")
            yield Label("", id="search-count")

    def action_toggle_follow(self) -> None:
        self.follow = not self.follow
        indicator = self.query_one("#log-follow-indicator", Label)
        if self.follow:
            indicator.update("[Follow: ON]")
            indicator.remove_class("off")
            # Scroll to end when re-enabling follow
            log = self.query_one("#log-content", RichLog)
            log.scroll_end(animate=False)
        else:
            indicator.update("[Follow: OFF]")
            indicator.add_class("off")

    def action_toggle_timestamps(self) -> None:
        self.show_timestamps = not self.show_timestamps
        indicator = self.query_one("#log-ts-indicator", Label)
        if self.show_timestamps:
            indicator.update("[Timestamps: ON]")
        else:
            indicator.update("[Timestamps: OFF]")
        # Re-render all lines with/without timestamps
        self._rerender()

    def action_search(self) -> None:
        search_bar = self.query_one("#log-search-bar")
        if search_bar.has_class("visible"):
            search_bar.remove_class("visible")
            self._search_term = ""
            self._rerender()
        else:
            search_bar.add_class("visible")
            self.query_one("#log-search-input", Input).focus()

    def action_clear_log(self) -> None:
        self._lines.clear()
        self._timestamps.clear()
        log = self.query_one("#log-content", RichLog)
        log.clear()
        self._update_line_count()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "log-search-input":
            self._search_term = event.value
            self._rerender()

    def write_line(self, text: str, timestamp: str = "") -> None:
        """Add a line to the log."""
        self._lines.append(text)
        self._timestamps.append(timestamp)
        display_text = self._format_line(text, timestamp)

        if not self._search_term or self._search_term.lower() in text.lower():
            log = self.query_one("#log-content", RichLog)
            log.write(display_text)
            if self.follow:
                log.scroll_end(animate=False)

        self._update_line_count()

    def _format_line(self, text: str, timestamp: str) -> str:
        if self.show_timestamps and timestamp:
            return f"[{timestamp}] {text}"
        return text

    def _rerender(self) -> None:
        """Re-render all lines (after search/timestamp change)."""
        log = self.query_one("#log-content", RichLog)
        log.clear()
        search = self._search_term.lower()
        match_count = 0
        for line, ts in zip(self._lines, self._timestamps, strict=True):
            if search and search not in line.lower():
                continue
            match_count += 1
            log.write(self._format_line(line, ts))

        if search:
            count_label = self.query_one("#search-count", Label)
            count_label.update(f"{match_count}/{len(self._lines)}")

        if self.follow:
            log.scroll_end(animate=False)

    def _update_line_count(self) -> None:
        label = self.query_one("#log-line-count", Label)
        label.update(f"{len(self._lines)} lines")

    async def stream_logs(
        self,
        log_iterator: AsyncIterator[str],
        *,
        parse_timestamps: bool = False,
    ) -> None:
        """Stream logs from an async iterator, writing each line."""
        self.stop_streaming()

        async def _stream() -> None:
            try:
                async for line in log_iterator:
                    timestamp = ""
                    text = line
                    if parse_timestamps and " " in line:
                        # Try to split timestamp from log line
                        # Podman format: "timestamp stdout/stderr message"
                        parts = line.split(" ", 2)
                        if len(parts) >= 3:
                            timestamp = parts[0]
                            text = parts[2] if len(parts) > 2 else parts[1]
                    self.write_line(text, timestamp)
            except asyncio.CancelledError:
                pass
            except Exception as e:
                self.write_line(f"[Stream error: {e}]")

        self._stream_task = asyncio.create_task(_stream())

    def stop_streaming(self) -> None:
        """Cancel any active streaming task."""
        if self._stream_task is not None and not self._stream_task.done():
            self._stream_task.cancel()
            self._stream_task = None

    def on_unmount(self) -> None:
        self.stop_streaming()
