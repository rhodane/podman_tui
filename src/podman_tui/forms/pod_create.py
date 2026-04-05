"""Pod create form dialog."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult

from podman_tui.widgets.form_dialog import FormDialog, FormField


class PodCreateForm(FormDialog):
    """Form for creating a new pod (Podman only)."""

    def __init__(self) -> None:
        super().__init__("Create Pod")

    def compose_fields(self) -> ComposeResult:
        yield FormField(
            "Name",
            "name",
            placeholder="Pod name",
            required=True,
        )
        yield FormField(
            "Ports",
            "ports",
            placeholder="e.g. 8080:80, 443:443",
            help_text="host:container pairs, comma-separated (published on pod infra)",
        )
        yield FormField(
            "Labels",
            "labels",
            placeholder="e.g. app=myapp, env=dev",
            help_text="key=value pairs, comma-separated",
        )
        yield FormField(
            "DNS Servers",
            "dns",
            placeholder="e.g. 8.8.8.8, 1.1.1.1",
            help_text="Comma-separated DNS server addresses",
        )
        yield FormField(
            "Hostname",
            "hostname",
            placeholder="Optional hostname for the pod",
        )

    def validate(self, values: dict[str, str]) -> str | None:
        if not values.get("name", "").strip():
            return "Pod name is required"
        ports = values.get("ports", "").strip()
        if ports:
            for pair in ports.split(","):
                pair = pair.strip()
                if not pair:
                    continue
                parts = pair.split(":")
                if len(parts) != 2:
                    return f"Invalid port mapping: '{pair}'. Use host:container format."
                try:
                    int(parts[0].strip())
                    int(parts[1].strip())
                except ValueError:
                    return f"Invalid port numbers in: '{pair}'"
        return None
