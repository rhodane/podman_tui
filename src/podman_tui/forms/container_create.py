"""Container create/run form dialog with full options."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Checkbox, Label

from podman_tui.widgets.form_dialog import FormDialog, FormField


class ContainerCreateForm(FormDialog):
    """Full-featured form for creating a new container.

    Organized into sections: General, Ports, Volumes, Environment,
    Network, Resources, Security, Restart, Labels.
    """

    DEFAULT_CSS = """
    ContainerCreateForm #form-container {
        width: 80;
        max-height: 90%;
    }

    ContainerCreateForm .section-header {
        text-style: bold underline;
        margin-top: 1;
        margin-bottom: 0;
        color: $accent;
    }
    """

    def __init__(self) -> None:
        super().__init__("Create Container")

    def compose_fields(self) -> ComposeResult:
        # ── General ──
        yield Label("General", classes="section-header")
        yield FormField(
            "Image",
            "image",
            placeholder="e.g. docker.io/library/nginx:latest",
            required=True,
        )
        yield FormField(
            "Name",
            "name",
            placeholder="Optional container name",
        )
        yield FormField(
            "Command",
            "command",
            placeholder="e.g. /bin/bash -c 'echo hello'",
            help_text="Override the default command (space-separated)",
        )
        yield FormField(
            "Entrypoint",
            "entrypoint",
            placeholder="e.g. /docker-entrypoint.sh",
            help_text="Override the image entrypoint",
        )
        yield FormField(
            "Working Directory",
            "working_dir",
            placeholder="e.g. /app",
        )
        yield FormField(
            "Hostname",
            "hostname",
            placeholder="Container hostname",
        )

        # ── Ports ──
        yield Label("Ports", classes="section-header")
        yield FormField(
            "Port Mappings",
            "ports",
            placeholder="e.g. 8080:80, 443:443/tcp",
            help_text="host:container[/protocol] pairs, comma-separated",
        )

        # ── Volumes ──
        yield Label("Volumes", classes="section-header")
        yield FormField(
            "Volume Mounts",
            "mounts",
            placeholder="e.g. /host/path:/container/path, vol_name:/data:ro",
            help_text="source:destination[:ro], comma-separated",
        )

        # ── Environment ──
        yield Label("Environment", classes="section-header")
        yield FormField(
            "Environment Variables",
            "env",
            placeholder="e.g. FOO=bar, DEBUG=1",
            help_text="KEY=VALUE pairs, comma-separated",
        )

        # ── Network ──
        yield Label("Network", classes="section-header")
        yield FormField(
            "Network",
            "network",
            placeholder="e.g. bridge, host, my-network",
            help_text="Network name or mode",
        )
        yield FormField(
            "DNS Servers",
            "dns",
            placeholder="e.g. 8.8.8.8, 1.1.1.1",
            help_text="Comma-separated DNS server addresses",
        )

        # ── Resources ──
        yield Label("Resources", classes="section-header")
        yield FormField(
            "CPU Limit",
            "cpu_limit",
            placeholder="e.g. 1.5 (number of CPUs)",
        )
        yield FormField(
            "Memory Limit",
            "memory_limit",
            placeholder="e.g. 512m, 1g",
            help_text="Supports suffixes: k, m, g",
        )

        # ── Security ──
        yield Label("Security", classes="section-header")
        yield FormField(
            "User",
            "user",
            placeholder="e.g. 1000:1000 or username",
        )
        yield Checkbox("Privileged mode", id="privileged")

        # ── Restart & Labels ──
        yield Label("Restart & Labels", classes="section-header")
        yield FormField(
            "Restart Policy",
            "restart_policy",
            placeholder="no, always, on-failure, unless-stopped",
            default="no",
        )
        yield FormField(
            "Labels",
            "labels",
            placeholder="e.g. app=web, version=1.0",
            help_text="key=value pairs, comma-separated",
        )

        # ── Pod ──
        yield Label("Pod (Podman only)", classes="section-header")
        yield FormField(
            "Pod",
            "pod",
            placeholder="Pod name or ID (leave empty for no pod)",
        )

        yield Checkbox("Start after creation", id="start_after", value=True)

    def validate(self, values: dict[str, str]) -> str | None:
        if not values.get("image", "").strip():
            return "Image is required"
        # Validate port format
        ports = values.get("ports", "").strip()
        if ports:
            for pair in ports.split(","):
                pair = pair.strip()
                if not pair:
                    continue
                # Strip protocol suffix
                port_part = pair.split("/")[0]
                parts = port_part.split(":")
                if len(parts) != 2:
                    return f"Invalid port mapping: '{pair}'. Use host:container format."
                try:
                    int(parts[0].strip())
                    int(parts[1].strip())
                except ValueError:
                    return f"Invalid port numbers in: '{pair}'"
        # Validate restart policy
        policy = values.get("restart_policy", "").strip()
        if policy and policy not in ("no", "always", "on-failure", "unless-stopped"):
            return f"Invalid restart policy: '{policy}'"
        # Validate CPU limit
        cpu = values.get("cpu_limit", "").strip()
        if cpu:
            try:
                float(cpu)
            except ValueError:
                return f"Invalid CPU limit: '{cpu}'. Must be a number."
        # Validate memory limit
        mem = values.get("memory_limit", "").strip()
        if mem and not _parse_memory_string(mem):
            return f"Invalid memory limit: '{mem}'. Use format like 512m or 1g."
        return None


def _parse_memory_string(mem: str) -> int | None:
    """Parse a memory string like '512m' or '1g' into bytes."""
    mem = mem.strip().lower()
    if not mem:
        return None
    multipliers = {"k": 1024, "m": 1024 * 1024, "g": 1024 * 1024 * 1024}
    if mem[-1] in multipliers:
        try:
            return int(float(mem[:-1]) * multipliers[mem[-1]])
        except ValueError:
            return None
    try:
        return int(mem)
    except ValueError:
        return None
