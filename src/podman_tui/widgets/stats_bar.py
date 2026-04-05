"""Real-time container resource stats display."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import asyncio
from typing import Any

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label


def _format_bytes(n: int | float) -> str:
    if n < 1024:
        return f"{n:.0f}B"
    elif n < 1024 * 1024:
        return f"{n / 1024:.1f}KB"
    elif n < 1024 * 1024 * 1024:
        return f"{n / (1024 * 1024):.1f}MB"
    else:
        return f"{n / (1024 * 1024 * 1024):.2f}GB"


def _parse_stats(data: dict[str, Any]) -> dict[str, str]:
    """Parse Podman stats response into display strings."""
    result: dict[str, str] = {}

    # CPU percentage
    cpu = data.get("CPU", data.get("cpu_stats", {}))
    if isinstance(cpu, (int, float)):
        result["cpu"] = f"{cpu:.1f}%"
    elif isinstance(cpu, dict):
        # Docker-style nested stats
        result["cpu"] = "N/A"
    else:
        result["cpu"] = str(cpu) if cpu else "N/A"

    # Memory
    mem_usage = data.get("MemUsage", data.get("memory_stats", {}).get("usage", 0))
    mem_limit = data.get("MemLimit", data.get("memory_stats", {}).get("limit", 0))
    if isinstance(mem_usage, (int, float)) and isinstance(mem_limit, (int, float)):
        result["memory"] = f"{_format_bytes(mem_usage)} / {_format_bytes(mem_limit)}"
    else:
        result["memory"] = str(mem_usage) if mem_usage else "N/A"

    mem_pct = data.get("MemPerc", 0)
    if isinstance(mem_pct, (int, float)):
        result["memory_pct"] = f"{mem_pct:.1f}%"
    else:
        result["memory_pct"] = str(mem_pct) if mem_pct else "N/A"

    # Network I/O
    net_in = data.get("NetInput", 0)
    net_out = data.get("NetOutput", 0)
    if isinstance(net_in, (int, float)) and isinstance(net_out, (int, float)):
        result["net_io"] = f"{_format_bytes(net_in)} / {_format_bytes(net_out)}"
    else:
        result["net_io"] = "N/A"

    # Block I/O
    block_in = data.get("BlockInput", 0)
    block_out = data.get("BlockOutput", 0)
    if isinstance(block_in, (int, float)) and isinstance(block_out, (int, float)):
        result["block_io"] = f"{_format_bytes(block_in)} / {_format_bytes(block_out)}"
    else:
        result["block_io"] = "N/A"

    # PIDs
    pids = data.get("PIDs", data.get("pids_stats", {}).get("current", 0))
    result["pids"] = str(pids) if pids else "N/A"

    return result


class StatsBar(Widget):
    """Displays real-time container resource stats in a horizontal bar."""

    DEFAULT_CSS = """
    StatsBar {
        height: 3;
        background: $panel;
        border-top: solid $border;
        padding: 0 1;
    }

    StatsBar #stats-title {
        text-style: bold;
        margin-bottom: 0;
    }

    StatsBar #stats-line {
        color: $text;
    }

    StatsBar #stats-error {
        color: $error;
        display: none;
    }

    StatsBar.hidden {
        display: none;
    }
    """

    container_id: reactive[str] = reactive("")

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._stream_task: asyncio.Task[None] | None = None

    def compose(self) -> ComposeResult:
        yield Label("Container Stats", id="stats-title")
        yield Label("No container selected", id="stats-line")
        yield Label("", id="stats-error")

    def watch_container_id(self, value: str) -> None:
        if value:
            self.remove_class("hidden")
        else:
            self.add_class("hidden")
            self._stop_stream()

    async def start_streaming(self, container_id: str) -> None:
        """Start streaming stats for a container."""
        self._stop_stream()
        self.container_id = container_id

        title = self.query_one("#stats-title", Label)
        title.update(f"Stats: {container_id[:12]}")

        async def _stream() -> None:
            try:
                backend = self.app.backend  # type: ignore[attr-defined]
                async for data in backend.stats_container(container_id, stream=True):
                    stats = _parse_stats(data)
                    line = (
                        f"CPU: {stats['cpu']}  "
                        f"Mem: {stats['memory']} ({stats['memory_pct']})  "
                        f"Net I/O: {stats['net_io']}  "
                        f"Block I/O: {stats['block_io']}  "
                        f"PIDs: {stats['pids']}"
                    )
                    self.query_one("#stats-line", Label).update(line)
            except asyncio.CancelledError:
                pass
            except Exception as e:
                error = self.query_one("#stats-error", Label)
                error.update(f"Stats error: {e}")
                error.display = True

        self._stream_task = asyncio.create_task(_stream())

    def stop(self) -> None:
        """Stop streaming and reset display."""
        self._stop_stream()
        self.container_id = ""
        self.query_one("#stats-line", Label).update("No container selected")
        self.query_one("#stats-error", Label).display = False

    def _stop_stream(self) -> None:
        if self._stream_task is not None and not self._stream_task.done():
            self._stream_task.cancel()
            self._stream_task = None

    def on_unmount(self) -> None:
        self._stop_stream()
