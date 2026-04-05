"""Network create form dialog."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Checkbox

from podman_tui.widgets.form_dialog import FormDialog, FormField


class NetworkCreateForm(FormDialog):
    """Form for creating a new network."""

    def __init__(self) -> None:
        super().__init__("Create Network")

    def compose_fields(self) -> ComposeResult:
        yield FormField(
            "Name",
            "name",
            placeholder="Network name",
            required=True,
        )
        yield FormField(
            "Driver",
            "driver",
            default="bridge",
            placeholder="bridge, macvlan, ipvlan",
        )
        yield FormField(
            "Subnet",
            "subnet",
            placeholder="e.g. 10.10.0.0/24",
            help_text="CIDR notation",
        )
        yield FormField(
            "Gateway",
            "gateway",
            placeholder="e.g. 10.10.0.1",
        )
        yield FormField(
            "Labels",
            "labels",
            placeholder="e.g. env=prod, team=backend",
            help_text="key=value pairs, comma-separated",
        )
        yield Checkbox("Internal (no external access)", id="internal")
        yield Checkbox("Enable IPv6", id="ipv6_enabled")

    def validate(self, values: dict[str, str]) -> str | None:
        if not values.get("name", "").strip():
            return "Network name is required"
        driver = values.get("driver", "").strip()
        if driver and driver not in ("bridge", "macvlan", "ipvlan"):
            return f"Invalid driver: '{driver}'"
        return None
