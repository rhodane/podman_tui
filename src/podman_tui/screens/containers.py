"""Container list and management screen."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import json
from collections.abc import AsyncGenerator, AsyncIterator
from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.widget import Widget
from textual.widgets import Label

from podman_tui.widgets.confirm_dialog import ConfirmDialog
from podman_tui.widgets.resource_table import ResourceTable

CONTAINER_COLUMNS = [
    ("name", "Name"),
    ("image", "Image"),
    ("status", "Status"),
    ("created", "Created"),
    ("ports", "Ports"),
    ("id", "ID"),
]


class ContainersScreen(Widget):
    """Main container management screen with full lifecycle support."""

    DEFAULT_CSS = """
    ContainersScreen {
        height: 1fr;
        width: 1fr;
    }

    ContainersScreen #screen-title {
        text-style: bold;
        padding: 0 1;
        margin-bottom: 1;
    }

    ContainersScreen #container-hints {
    }
    """

    BINDINGS = [
        Binding("s", "start", "Start", show=True),
        Binding("t", "stop", "Stop", show=True),
        Binding("r", "restart", "Restart", show=True),
        Binding("p", "pause", "Pause", show=True),
        Binding("u", "unpause", "Unpause", show=True),
        Binding("l", "logs", "Logs", show=True),
        Binding("x", "exec", "Exec", show=True),
        Binding("i", "stats", "Stats", show=True),
        Binding("f4", "inspect", "Inspect", show=True),
        Binding("f7", "create", "Create", show=True),
        Binding("f8", "remove", "Remove", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Label("Containers", id="screen-title")
        yield ResourceTable(
            columns=CONTAINER_COLUMNS,
            empty_message="No containers found. Press F7 to create one.",
            id="container-table",
        )
        yield Label(
            "S=Start T=Stop R=Restart P=Pause U=Unpause "
            "L=Logs X=Exec I=Stats F4=Inspect F7=Create F8=Remove",
            id="container-hints",
            classes="hints-bar",
        )

    async def on_mount(self) -> None:
        await self.refresh_data()

    async def refresh_data(self) -> None:
        """Fetch containers from the backend and populate the table."""
        app = self.app
        if not getattr(app, "backend_ready", False):
            return
        try:
            containers = await app.backend.list_containers(all=True)  # type: ignore[attr-defined]
            rows = [
                {
                    "id": c.short_id,
                    "name": c.name,
                    "image": c.image,
                    "status": c.status,
                    "created": (c.created.strftime("%Y-%m-%d %H:%M") if c.created else ""),
                    "ports": c.ports_display,
                    "_full_id": c.id,
                    "_name": c.name,
                }
                for c in containers
            ]
            table = self.query_one("#container-table", ResourceTable)
            table.set_rows(rows, key_field="id")
        except Exception as e:
            self.app.notify(f"Error loading containers: {e}", severity="error")

    def _get_selected(self) -> tuple[str | None, str]:
        """Get the selected container's full ID and name."""
        table = self.query_one("#container-table", ResourceTable)
        key = table.selected_row_key
        if key and key in table._row_data:
            data = table._row_data[key]
            return data.get("_full_id", key), data.get("_name", key)
        return None, ""

    def _get_selected_id(self) -> str | None:
        cid, _ = self._get_selected()
        return cid

    # ── Lifecycle actions ───────────────────────────────────────

    async def action_start(self) -> None:
        container_id = self._get_selected_id()
        if not container_id:
            return
        try:
            await self.app.backend.start_container(container_id)  # type: ignore[attr-defined]
            self.app.notify("Container started")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_stop(self) -> None:
        container_id = self._get_selected_id()
        if not container_id:
            return
        try:
            await self.app.backend.stop_container(container_id)  # type: ignore[attr-defined]
            self.app.notify("Container stopped")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_restart(self) -> None:
        container_id = self._get_selected_id()
        if not container_id:
            return
        try:
            await self.app.backend.restart_container(container_id)  # type: ignore[attr-defined]
            self.app.notify("Container restarted")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_pause(self) -> None:
        container_id = self._get_selected_id()
        if not container_id:
            return
        try:
            await self.app.backend.pause_container(container_id)  # type: ignore[attr-defined]
            self.app.notify("Container paused")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_unpause(self) -> None:
        container_id = self._get_selected_id()
        if not container_id:
            return
        try:
            await self.app.backend.unpause_container(container_id)  # type: ignore[attr-defined]
            self.app.notify("Container unpaused")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    # ── Remove ──────────────────────────────────────────────────

    async def action_remove(self) -> None:
        container_id = self._get_selected_id()
        if not container_id:
            return

        def on_confirm(result: bool | None) -> None:
            if result:
                self.app.call_later(self._do_remove, container_id)

        dialog = ConfirmDialog(
            "Remove Container",
            f"Remove container {container_id[:12]}?",
            force_option=True,
            force_label="Force (stop if running)",
        )
        self.app.push_screen(dialog, on_confirm)

    async def _do_remove(self, container_id: str) -> None:
        try:
            await self.app.backend.remove_container(  # type: ignore[attr-defined]
                container_id, force=True
            )
            self.app.notify("Container removed")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    # ── Inspect ─────────────────────────────────────────────────

    async def action_inspect(self) -> None:
        container_id = self._get_selected_id()
        if not container_id:
            return
        try:
            data = await self.app.backend.inspect_container(  # type: ignore[attr-defined]
                container_id
            )
            from podman_tui.widgets.bottom_panel import BottomPanel

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            panel.clear()
            panel.show(f"Container: {container_id[:12]}")
            panel.write_line(json.dumps(data, indent=2, default=str))
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    # ── Create ──────────────────────────────────────────────────

    async def action_create(self) -> None:
        from podman_tui.forms.container_create import ContainerCreateForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(self._do_create, values)

        self.app.push_screen(ContainerCreateForm(), on_result)

    async def _do_create(self, values: dict[str, str]) -> None:
        from podman_tui.forms.parsing import container_config_from_form

        try:
            config = container_config_from_form(values)
            container_id = await self.app.backend.create_container(config)  # type: ignore[attr-defined]
            start_after = values.get("start_after", "") == "True"
            if start_after:
                await self.app.backend.start_container(container_id)  # type: ignore[attr-defined]
                self.app.notify(f"Container created and started: {container_id[:12]}")
            else:
                self.app.notify(f"Container created: {container_id[:12]}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error creating container: {e}", severity="error")

    # ── Logs (streaming with follow/search) ─────────────────────

    async def action_logs(self) -> None:
        container_id, name = self._get_selected()
        if not container_id:
            return
        try:
            from podman_tui.widgets.bottom_panel import BottomPanel

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            log_iter = self.app.backend.logs_container(  # type: ignore[attr-defined]
                container_id, follow=True, tail=100
            )
            panel.show_logs(
                f"Logs: {name or container_id[:12]}",
                log_iter,
                parse_timestamps=True,
            )
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    # ── Exec ────────────────────────────────────────────────────

    async def action_exec(self) -> None:
        container_id, name = self._get_selected()
        if not container_id:
            return
        from podman_tui.widgets.bottom_panel import BottomPanel

        panel = self.app.query_one("#bottom-panel", BottomPanel)
        panel.show_exec(container_id, container_name=name)

    # ── Stats ───────────────────────────────────────────────────

    async def action_stats(self) -> None:
        container_id, name = self._get_selected()
        if not container_id:
            return
        try:
            from podman_tui.widgets.bottom_panel import BottomPanel

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            stats_iter = self.app.backend.stats_container(  # type: ignore[attr-defined]
                container_id, stream=True
            )
            panel.show_logs(f"Stats: {name or container_id[:12]}", self._format_stats(stats_iter))
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    @staticmethod
    async def _format_stats(stats_iter: AsyncIterator[dict[str, Any]]) -> AsyncGenerator[str]:
        """Convert stats dict stream to formatted string lines."""
        from podman_tui.widgets.stats_bar import _parse_stats

        async for data in stats_iter:
            stats = _parse_stats(data)
            yield (
                f"CPU: {stats['cpu']}  "
                f"Mem: {stats['memory']} ({stats['memory_pct']})  "
                f"Net I/O: {stats['net_io']}  "
                f"Block I/O: {stats['block_io']}  "
                f"PIDs: {stats['pids']}"
            )
