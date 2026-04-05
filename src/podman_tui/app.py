"""Main Textual application for podman-tui."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import contextlib
from typing import Any

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Footer

from podman_tui.backend.base import RuntimeBackend, RuntimeType
from podman_tui.backend.connection import Connection, detect_runtime
from podman_tui.backend.podman import PodmanBackend
from podman_tui.config import AppConfig
from podman_tui.screens.containers import ContainersScreen
from podman_tui.screens.images import ImagesScreen
from podman_tui.screens.networks import NetworksScreen
from podman_tui.screens.pods import PodsScreen
from podman_tui.screens.system import SystemScreen
from podman_tui.screens.volumes import VolumesScreen
from podman_tui.widgets.bottom_panel import BottomPanel
from podman_tui.widgets.sidebar import Sidebar


class PodmanTUI(App[None]):
    """Terminal UI for managing Podman and Docker containers."""

    TITLE = "podman-tui"
    CSS_PATH = "styles/app.tcss"

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit"),
        Binding("f1", "help", "Help"),
        Binding("f2", "about", "About"),
        Binding("f5", "refresh", "Refresh"),
        Binding("ctrl+l", "toggle_bottom_panel", "Toggle Log Panel"),
        Binding("ctrl+f", "fullscreen_bottom_panel", "Fullscreen Panel"),
        Binding("tab", "cycle_focus", "Cycle Focus"),
    ]

    def __init__(
        self,
        config: AppConfig | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.app_config = config or AppConfig()
        self._connection: Connection | None = None
        self._backend: RuntimeBackend | None = None
        self._refresh_timer: object | None = None
        self.backend_ready: bool = False

    @property
    def backend(self) -> RuntimeBackend:
        assert self._backend is not None, "Backend not initialized"
        return self._backend

    @property
    def connection(self) -> Connection:
        assert self._connection is not None, "Connection not initialized"
        return self._connection

    async def _initialize_backend(self) -> None:
        """Detect runtime and establish connection."""
        preferred = None
        if self.app_config.runtime:
            preferred = RuntimeType(self.app_config.runtime)

        conn_config = detect_runtime(preferred)
        self._connection = Connection(config=conn_config)

        if conn_config.runtime == RuntimeType.PODMAN:
            self._backend = PodmanBackend(self._connection)
        else:
            # Docker backend will be added in Phase 5
            raise NotImplementedError("Docker backend not yet implemented")

    def compose(self) -> ComposeResult:
        with Horizontal(id="main-layout"):
            yield Sidebar(id="sidebar")
            yield ContainersScreen(id="content-area")
        yield BottomPanel(id="bottom-panel")
        yield Footer()

    async def on_mount(self) -> None:
        try:
            await self._initialize_backend()
            # Ping to verify connection
            if self._connection and await self._connection.ping():
                self.backend_ready = True
                self.notify("Connected to " + self._connection.runtime_type.value)
                # Refresh the initial content screen now that backend is ready
                content = self.query_one("#content-area")
                if hasattr(content, "refresh_data"):
                    await content.refresh_data()
                # Start auto-refresh timer
                self._refresh_timer = self.set_interval(
                    self.app_config.refresh_interval,
                    self._do_auto_refresh,
                )
                # Initial count update
                await self._update_sidebar_counts()
            else:
                self.notify("Failed to connect to runtime", severity="error")
        except Exception as e:
            self.notify(f"Startup error: {e}", severity="error")

    async def on_unmount(self) -> None:
        if self._connection:
            await self._connection.close()

    # ── Auto-refresh ────────────────────────────────────────────

    async def _do_auto_refresh(self) -> None:
        """Periodically refresh the active content and sidebar counts."""
        if self._backend is None:
            return
        content = self.query_one("#content-area")
        if hasattr(content, "refresh_data"):
            with contextlib.suppress(Exception):
                await content.refresh_data()
        await self._update_sidebar_counts()

    async def _update_sidebar_counts(self) -> None:
        """Fetch resource counts and update sidebar badges."""
        if self._backend is None:
            return
        try:
            counts: dict[str, int] = {}
            containers = await self._backend.list_containers(all=True)
            counts["containers"] = len(containers)
            images = await self._backend.list_images()
            counts["images"] = len(images)
            volumes = await self._backend.list_volumes()
            counts["volumes"] = len(volumes)
            networks = await self._backend.list_networks()
            counts["networks"] = len(networks)
            if self._backend.supports_pods:
                pods = await self._backend.list_pods()
                counts["pods"] = len(pods)
            sidebar = self.query_one("#sidebar", Sidebar)
            sidebar.update_counts(counts)
        except Exception:
            pass  # Silently skip count errors

    # ── Actions ─────────────────────────────────────────────────

    async def action_refresh(self) -> None:
        """Refresh the current resource view and sidebar counts."""
        content = self.query_one("#content-area")
        if hasattr(content, "refresh_data"):
            await content.refresh_data()
        await self._update_sidebar_counts()

    def action_toggle_bottom_panel(self) -> None:
        panel = self.query_one("#bottom-panel", BottomPanel)
        panel.toggle()

    def action_fullscreen_bottom_panel(self) -> None:
        panel = self.query_one("#bottom-panel", BottomPanel)
        panel.toggle_fullscreen()

    def action_help(self) -> None:
        from podman_tui.screens.help import HelpScreen

        self.push_screen(HelpScreen())

    def action_about(self) -> None:
        from podman_tui.screens.about import AboutScreen

        self.push_screen(AboutScreen())

    def action_cycle_focus(self) -> None:
        self.screen.focus_next()

    # ── Sidebar Navigation ──────────────────────────────────────

    async def on_sidebar_section_selected(self, message: Sidebar.SectionSelected) -> None:
        """Handle sidebar navigation."""
        await self.switch_content(message.section)

    async def switch_content(self, section: str) -> None:
        """Switch the main content area to a different resource screen."""
        content_area = self.query_one("#content-area")
        screen_map: dict[str, type] = {
            "containers": ContainersScreen,
            "images": ImagesScreen,
            "volumes": VolumesScreen,
            "networks": NetworksScreen,
            "pods": PodsScreen,
            "system": SystemScreen,
        }
        target_cls = screen_map.get(section)
        if target_cls is None:
            return
        if type(content_area) is target_cls:
            return
        new_screen = target_cls(id="content-area")
        await content_area.remove()
        await self.query_one("#main-layout").mount(new_screen)
