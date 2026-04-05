"""Volume list and management screen."""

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

VOLUME_COLUMNS = [
    ("name", "Name"),
    ("driver", "Driver"),
    ("mountpoint", "Mountpoint"),
    ("created", "Created"),
]


class VolumesScreen(Widget):
    """Main volume management screen."""

    DEFAULT_CSS = """
    VolumesScreen {
        height: 1fr;
        width: 1fr;
    }

    VolumesScreen #screen-title {
        text-style: bold;
        padding: 0 1;
        margin-bottom: 1;
    }

    VolumesScreen #volume-hints {
    }
    """

    BINDINGS = [
        Binding("f4", "inspect", "Inspect", show=True),
        Binding("f7", "create", "Create", show=True),
        Binding("f8", "remove", "Remove", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Label("Volumes", id="screen-title")
        yield ResourceTable(
            columns=VOLUME_COLUMNS,
            empty_message="No volumes found. Press F7 to create one.",
            id="volume-table",
        )
        yield Label("F4=Inspect  F7=Create  F8=Remove", id="volume-hints", classes="hints-bar")

    async def on_mount(self) -> None:
        await self.refresh_data()

    async def refresh_data(self) -> None:
        app = self.app
        if not getattr(app, "backend_ready", False):
            return
        try:
            volumes = await app.backend.list_volumes()  # type: ignore[attr-defined]
            rows = [
                {
                    "name": v.name,
                    "driver": v.driver,
                    "mountpoint": v.mountpoint,
                    "created": v.created.strftime("%Y-%m-%d %H:%M") if v.created else "",
                }
                for v in volumes
            ]
            table = self.query_one("#volume-table", ResourceTable)
            table.set_rows(rows, key_field="name")
        except Exception as e:
            self.app.notify(f"Error loading volumes: {e}", severity="error")

    def _get_selected_name(self) -> str | None:
        table = self.query_one("#volume-table", ResourceTable)
        return table.selected_row_key

    async def action_remove(self) -> None:
        name = self._get_selected_name()
        if not name:
            return

        def on_confirm(result: bool | None) -> None:
            if result:
                self.app.call_later(self._do_remove, name)

        dialog = ConfirmDialog(
            "Remove Volume",
            f"Remove volume '{name}'?",
            force_option=True,
        )
        self.app.push_screen(dialog, on_confirm)

    async def _do_remove(self, name: str) -> None:
        try:
            await self.app.backend.remove_volume(name, force=True)  # type: ignore[attr-defined]
            self.app.notify("Volume removed")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_inspect(self) -> None:
        name = self._get_selected_name()
        if not name:
            return
        try:
            data = await self.app.backend.inspect_volume(name)  # type: ignore[attr-defined]
            from podman_tui.widgets.bottom_panel import BottomPanel

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            panel.clear()
            panel.show(f"Volume: {name}")
            panel.write_line(json.dumps(data, indent=2, default=str))
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_create(self) -> None:
        from podman_tui.forms.volume_create import VolumeCreateForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(self._do_create, values)

        self.app.push_screen(VolumeCreateForm(), on_result)

    async def _do_create(self, values: dict[str, str]) -> None:
        from podman_tui.forms.parsing import volume_config_from_form

        try:
            config = volume_config_from_form(values)
            volume = await self.app.backend.create_volume(config)  # type: ignore[attr-defined]
            self.app.notify(f"Volume created: {volume.name}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error creating volume: {e}", severity="error")
