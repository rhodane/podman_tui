"""Pod list and management screen (Podman only)."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import json

from textual.app import ComposeResult
from textual.binding import Binding
from textual.widget import Widget
from textual.widgets import Label

from podman_tui.widgets.confirm_dialog import ConfirmDialog
from podman_tui.widgets.resource_table import ResourceTable

POD_COLUMNS = [
    ("name", "Name"),
    ("status", "Status"),
    ("containers", "# Containers"),
    ("created", "Created"),
    ("infra_id", "Infra ID"),
]


class PodsScreen(Widget):
    """Main pod management screen. Only available with Podman runtime."""

    DEFAULT_CSS = """
    PodsScreen {
        height: 1fr;
        width: 1fr;
    }

    PodsScreen #screen-title {
        text-style: bold;
        padding: 0 1;
        margin-bottom: 1;
    }

    PodsScreen #pod-hints {
    }
    """

    BINDINGS = [
        Binding("s", "start", "Start", show=True),
        Binding("t", "stop", "Stop", show=True),
        Binding("r", "restart", "Restart", show=True),
        Binding("f4", "inspect", "Inspect", show=True),
        Binding("f7", "create", "Create", show=True),
        Binding("f8", "remove", "Remove", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Label("Pods", id="screen-title")
        yield ResourceTable(
            columns=POD_COLUMNS,
            empty_message="No pods found. Press F7 to create one.",
            id="pod-table",
        )
        yield Label(
            "S=Start  T=Stop  R=Restart  F4=Inspect  F7=Create  F8=Remove",
            id="pod-hints",
            classes="hints-bar",
        )

    async def on_mount(self) -> None:
        await self.refresh_data()

    async def refresh_data(self) -> None:
        app = self.app
        if not getattr(app, "backend_ready", False):
            return
        try:
            pods = await app.backend.list_pods()  # type: ignore[attr-defined]
            rows = [
                {
                    "id": p.short_id,
                    "name": p.name,
                    "status": p.status.value,
                    "containers": str(p.num_containers),
                    "created": p.created.strftime("%Y-%m-%d %H:%M") if p.created else "",
                    "infra_id": p.infra_id[:12] if p.infra_id else "",
                    "_full_id": p.id,
                }
                for p in pods
            ]
            table = self.query_one("#pod-table", ResourceTable)
            table.set_rows(rows, key_field="id")
        except Exception as e:
            self.app.notify(f"Error loading pods: {e}", severity="error")

    def _get_selected_id(self) -> str | None:
        table = self.query_one("#pod-table", ResourceTable)
        key = table.selected_row_key
        if key and key in table._row_data:
            return str(table._row_data[key].get("_full_id", key))
        return None

    async def action_start(self) -> None:
        pod_id = self._get_selected_id()
        if not pod_id:
            return
        try:
            await self.app.backend.start_pod(pod_id)  # type: ignore[attr-defined]
            self.app.notify("Pod started")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_stop(self) -> None:
        pod_id = self._get_selected_id()
        if not pod_id:
            return
        try:
            await self.app.backend.stop_pod(pod_id)  # type: ignore[attr-defined]
            self.app.notify("Pod stopped")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_restart(self) -> None:
        pod_id = self._get_selected_id()
        if not pod_id:
            return
        try:
            await self.app.backend.restart_pod(pod_id)  # type: ignore[attr-defined]
            self.app.notify("Pod restarted")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_remove(self) -> None:
        pod_id = self._get_selected_id()
        if not pod_id:
            return

        def on_confirm(result: bool | None) -> None:
            if result:
                self.app.call_later(self._do_remove, pod_id)

        dialog = ConfirmDialog(
            "Remove Pod",
            f"Remove pod {pod_id[:12]}?",
            force_option=True,
            force_label="Force (remove all containers)",
        )
        self.app.push_screen(dialog, on_confirm)

    async def _do_remove(self, pod_id: str) -> None:
        try:
            await self.app.backend.remove_pod(pod_id, force=True)  # type: ignore[attr-defined]
            self.app.notify("Pod removed")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_inspect(self) -> None:
        pod_id = self._get_selected_id()
        if not pod_id:
            return
        try:
            data = await self.app.backend.inspect_pod(pod_id)  # type: ignore[attr-defined]
            from podman_tui.widgets.bottom_panel import BottomPanel

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            panel.clear()
            panel.show(f"Pod: {pod_id[:12]}")
            panel.write_line(json.dumps(data, indent=2, default=str))
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_create(self) -> None:
        from podman_tui.forms.pod_create import PodCreateForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(self._do_create, values)

        self.app.push_screen(PodCreateForm(), on_result)

    async def _do_create(self, values: dict[str, str]) -> None:
        from podman_tui.forms.parsing import pod_config_from_form

        try:
            config = pod_config_from_form(values)
            pod_id = await self.app.backend.create_pod(config)  # type: ignore[attr-defined]
            self.app.notify(f"Pod created: {pod_id[:12]}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error creating pod: {e}", severity="error")
