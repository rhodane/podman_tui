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

    _labels_mounted: bool = False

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

            rc = info.resource_counts

            # Build disk usage strings
            du_images = ""
            du_containers = ""
            du_volumes = ""
            if isinstance(du, dict):
                images_du = du.get("Images", [])
                if images_du:
                    total = sum(i.get("Size", 0) for i in images_du)
                    reclaimable = sum(
                        i.get("Size", 0) for i in images_du if not i.get("Containers", 0)
                    )
                    du_images = (
                        f"Images: {_format_bytes(total)} total, "
                        f"{_format_bytes(reclaimable)} reclaimable"
                    )
                containers_du = du.get("Containers", [])
                if containers_du:
                    total = sum(c.get("RWSize", 0) for c in containers_du)
                    du_containers = f"Containers: {_format_bytes(total)} writable layers"
                volumes_du = du.get("Volumes", [])
                if volumes_du:
                    total = sum(v.get("Size", 0) for v in volumes_du)
                    du_volumes = f"Volumes: {_format_bytes(total)} total"

            labels: dict[str, str] = {
                "sys-runtime-type": (
                    f"Type: {info.runtime_type}   Version: {info.runtime_version}"
                ),
                "sys-runtime-os": (f"OS: {info.os}   Kernel: {info.kernel}   Arch: {info.arch}"),
                "sys-runtime-storage": f"Storage driver: {info.storage_driver}",
                "sys-runtime-root": f"Root: {info.root_dir}",
                "sys-runtime-registries": (
                    f"Registries: {', '.join(info.registries)}" if info.registries else ""
                ),
                "sys-resources-counts": (
                    f"Containers: {rc.containers_total} "
                    f"({rc.containers_running} running, {rc.containers_stopped} stopped)"
                ),
                "sys-resources-summary": (
                    f"Images: {rc.images}   "
                    f"Volumes: {rc.volumes}   "
                    f"Networks: {rc.networks}   "
                    f"Pods: {rc.pods}"
                ),
                "sys-du-images": du_images,
                "sys-du-containers": du_containers,
                "sys-du-volumes": du_volumes,
            }

            if self._labels_mounted:
                # Update existing labels in place
                for label_id, text in labels.items():
                    self.query_one(f"#{label_id}", Label).update(text)
            else:
                # First render — mount all labels
                content = self.query_one("#system-content", Vertical)
                await content.mount(Label("Runtime", classes="section-title"))
                for label_id in [
                    "sys-runtime-type",
                    "sys-runtime-os",
                    "sys-runtime-storage",
                    "sys-runtime-root",
                    "sys-runtime-registries",
                ]:
                    await content.mount(Label(labels[label_id], id=label_id, classes="info-line"))
                await content.mount(Label("Resources", classes="section-title"))
                for label_id in ["sys-resources-counts", "sys-resources-summary"]:
                    await content.mount(Label(labels[label_id], id=label_id, classes="info-line"))
                await content.mount(Label("Disk Usage", classes="section-title"))
                for label_id in ["sys-du-images", "sys-du-containers", "sys-du-volumes"]:
                    await content.mount(Label(labels[label_id], id=label_id, classes="info-line"))
                self._labels_mounted = True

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
