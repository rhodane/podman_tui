"""System info dashboard and disk usage screen."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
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


class SystemScreen(Widget):
    """System info dashboard with runtime details, resource counts, and disk usage."""

    DEFAULT_CSS = """
    SystemScreen {
        height: 1fr;
        width: 1fr;
    }

    SystemScreen #screen-title {
        text-style: bold;
        padding: 0 1;
        margin-bottom: 1;
    }

    SystemScreen #system-hints {
    }

    SystemScreen .section-title {
        text-style: bold underline;
        margin-top: 1;
        margin-bottom: 0;
        padding: 0 1;
        color: $accent;
    }

    SystemScreen .info-line {
        padding: 0 3;
    }

    SystemScreen #system-content {
        height: 1fr;
        overflow-y: auto;
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("p", "prune", "Prune", show=True),
        Binding("f5", "refresh_system", "Refresh", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Label("System", id="screen-title")
        yield Vertical(id="system-content")
        yield Label(
            "P=Prune  F5=Refresh",
            id="system-hints",
            classes="hints-bar",
        )

    async def on_mount(self) -> None:
        await self.refresh_data()

    async def refresh_data(self) -> None:
        app = self.app
        if not getattr(app, "backend_ready", False):
            return
        try:
            info = await app.backend.system_info()  # type: ignore[attr-defined]
            du = await app.backend.disk_usage()  # type: ignore[attr-defined]

            content = self.query_one("#system-content", Vertical)
            await content.remove_children()

            # Runtime info
            await content.mount(Label("Runtime", classes="section-title"))
            await content.mount(
                Label(
                    f"Type: {info.runtime_type}   Version: {info.runtime_version}",
                    classes="info-line",
                )
            )
            await content.mount(
                Label(
                    f"OS: {info.os}   Kernel: {info.kernel}   Arch: {info.arch}",
                    classes="info-line",
                )
            )
            await content.mount(
                Label(
                    f"Storage driver: {info.storage_driver}",
                    classes="info-line",
                )
            )
            await content.mount(
                Label(
                    f"Root: {info.root_dir}",
                    classes="info-line",
                )
            )
            if info.registries:
                await content.mount(
                    Label(
                        f"Registries: {', '.join(info.registries)}",
                        classes="info-line",
                    )
                )

            # Resource counts
            rc = info.resource_counts
            await content.mount(Label("Resources", classes="section-title"))
            await content.mount(
                Label(
                    f"Containers: {rc.containers_total} "
                    f"({rc.containers_running} running, {rc.containers_stopped} stopped)",
                    classes="info-line",
                )
            )
            await content.mount(
                Label(
                    f"Images: {rc.images}   "
                    f"Volumes: {rc.volumes}   "
                    f"Networks: {rc.networks}   "
                    f"Pods: {rc.pods}",
                    classes="info-line",
                )
            )

            # Disk usage
            await content.mount(Label("Disk Usage", classes="section-title"))
            if isinstance(du, dict):
                # Images
                images_du = du.get("Images", [])
                if images_du:
                    total = sum(i.get("Size", 0) for i in images_du)
                    reclaimable = sum(
                        i.get("Size", 0) for i in images_du if not i.get("Containers", 0)
                    )
                    await content.mount(
                        Label(
                            f"Images: {_format_bytes(total)} total, "
                            f"{_format_bytes(reclaimable)} reclaimable",
                            classes="info-line",
                        )
                    )

                # Containers
                containers_du = du.get("Containers", [])
                if containers_du:
                    total = sum(c.get("RWSize", 0) for c in containers_du)
                    await content.mount(
                        Label(
                            f"Containers: {_format_bytes(total)} writable layers",
                            classes="info-line",
                        )
                    )

                # Volumes
                volumes_du = du.get("Volumes", [])
                if volumes_du:
                    total = sum(v.get("Size", 0) for v in volumes_du)
                    await content.mount(
                        Label(
                            f"Volumes: {_format_bytes(total)} total",
                            classes="info-line",
                        )
                    )

        except Exception as e:
            self.app.notify(f"Error loading system info: {e}", severity="error")

    async def action_refresh_system(self) -> None:
        await self.refresh_data()

    async def action_prune(self) -> None:
        from podman_tui.screens.prune import PruneDialog

        def on_result(result: bool | None) -> None:
            if result:
                self.app.call_later(self.refresh_data)

        self.app.push_screen(PruneDialog(), on_result)
