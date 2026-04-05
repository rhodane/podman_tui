"""Network list and management screen."""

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

NETWORK_COLUMNS = [
    ("name", "Name"),
    ("driver", "Driver"),
    ("subnet", "Subnet"),
    ("gateway", "Gateway"),
    ("id", "ID"),
]


class NetworksScreen(Widget):
    """Main network management screen."""

    DEFAULT_CSS = """
    NetworksScreen {
        height: 1fr;
        width: 1fr;
    }

    NetworksScreen #screen-title {
        text-style: bold;
        padding: 0 1;
        margin-bottom: 1;
    }

    NetworksScreen #network-hints {
    }
    """

    BINDINGS = [
        Binding("f4", "inspect", "Inspect", show=True),
        Binding("f7", "create", "Create", show=True),
        Binding("f8", "remove", "Remove", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Label("Networks", id="screen-title")
        yield ResourceTable(
            columns=NETWORK_COLUMNS,
            empty_message="No networks found. Press F7 to create one.",
            id="network-table",
        )
        yield Label("F4=Inspect  F7=Create  F8=Remove", id="network-hints", classes="hints-bar")

    async def on_mount(self) -> None:
        await self.refresh_data()

    async def refresh_data(self) -> None:
        app = self.app
        if not getattr(app, "backend_ready", False):
            return
        try:
            networks = await app.backend.list_networks()  # type: ignore[attr-defined]
            rows = [
                {
                    "id": n.short_id,
                    "name": n.name,
                    "driver": n.driver,
                    "subnet": n.subnet_display,
                    "gateway": n.gateway_display,
                    "_full_id": n.id,
                }
                for n in networks
            ]
            table = self.query_one("#network-table", ResourceTable)
            table.set_rows(rows, key_field="id")
        except Exception as e:
            self.app.notify(f"Error loading networks: {e}", severity="error")

    def _get_selected_id(self) -> str | None:
        table = self.query_one("#network-table", ResourceTable)
        key = table.selected_row_key
        if key and key in table._row_data:
            return str(table._row_data[key].get("_full_id", key))
        return None

    async def action_remove(self) -> None:
        network_id = self._get_selected_id()
        if not network_id:
            return

        def on_confirm(result: bool | None) -> None:
            if result:
                self.app.call_later(self._do_remove, network_id)

        dialog = ConfirmDialog(
            "Remove Network",
            f"Remove network {network_id[:12]}?",
        )
        self.app.push_screen(dialog, on_confirm)

    async def _do_remove(self, network_id: str) -> None:
        try:
            await self.app.backend.remove_network(network_id)  # type: ignore[attr-defined]
            self.app.notify("Network removed")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_inspect(self) -> None:
        network_id = self._get_selected_id()
        if not network_id:
            return
        try:
            data = await self.app.backend.inspect_network(network_id)  # type: ignore[attr-defined]
            from podman_tui.widgets.bottom_panel import BottomPanel

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            panel.clear()
            panel.show(f"Network: {network_id[:12]}")
            panel.write_line(json.dumps(data, indent=2, default=str))
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    async def action_create(self) -> None:
        from podman_tui.forms.network_create import NetworkCreateForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(self._do_create, values)

        self.app.push_screen(NetworkCreateForm(), on_result)

    async def _do_create(self, values: dict[str, str]) -> None:
        from podman_tui.forms.parsing import network_config_from_form

        try:
            config = network_config_from_form(values)
            network = await self.app.backend.create_network(config)  # type: ignore[attr-defined]
            self.app.notify(f"Network created: {network.name}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error creating network: {e}", severity="error")
