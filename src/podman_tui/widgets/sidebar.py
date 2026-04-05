"""Left sidebar navigation widget."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, ListItem, ListView


class SidebarItem(ListItem):
    """A single navigation item in the sidebar."""

    def __init__(self, label: str, section: str, count: int = 0) -> None:
        super().__init__()
        self.section = section
        self._label = label
        self._count = count

    def compose(self) -> ComposeResult:
        display = self._label
        if self._count > 0:
            display += f" ({self._count})"
        yield Label(display)

    def update_count(self, count: int) -> None:
        self._count = count
        label = self.query_one(Label)
        display = self._label
        if count > 0:
            display += f" ({count})"
        label.update(display)


class Sidebar(Widget):
    """Left sidebar with resource category navigation."""

    DEFAULT_CSS = """
    Sidebar {
        width: 24;
        dock: left;
        background: $surface;
        border-right: thick $border;
    }

    Sidebar ListView {
        background: $surface;
    }

    Sidebar #sidebar-title {
        text-style: bold;
        padding: 1 2;
        color: $accent;
    }
    """

    class SectionSelected(Message):
        """Posted when a sidebar section is selected."""

        def __init__(self, section: str) -> None:
            super().__init__()
            self.section = section

    active_section: reactive[str] = reactive("containers")

    SECTIONS = [
        ("Containers", "containers"),
        ("Images", "images"),
        ("Volumes", "volumes"),
        ("Networks", "networks"),
        ("Pods", "pods"),
        ("System", "system"),
    ]

    def compose(self) -> ComposeResult:
        yield Label("podman-tui", id="sidebar-title")
        items = [SidebarItem(label, section) for label, section in self.SECTIONS]
        yield ListView(*items, id="sidebar-list")

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        if isinstance(item, SidebarItem):
            self.active_section = item.section
            self.post_message(self.SectionSelected(item.section))

    def on_mount(self) -> None:
        # Check if pods should be hidden (Docker runtime)
        app = self.app
        if getattr(app, "backend_ready", False) and not app.backend.supports_pods:  # type: ignore[attr-defined]
            self._hide_pods()

    def _hide_pods(self) -> None:
        """Hide the pods entry when using Docker."""
        listview = self.query_one("#sidebar-list", ListView)
        for item in listview.children:
            if isinstance(item, SidebarItem) and item.section == "pods":
                item.display = False
                break

    def update_counts(self, counts: dict[str, int]) -> None:
        """Update resource count badges on sidebar items."""
        listview = self.query_one("#sidebar-list", ListView)
        for item in listview.children:
            if isinstance(item, SidebarItem) and item.section in counts:
                item.update_count(counts[item.section])
