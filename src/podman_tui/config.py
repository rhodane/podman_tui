"""Application configuration and keybinding defaults."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AppConfig:
    """Global application configuration."""

    # Runtime preference (None = auto-detect)
    runtime: str | None = None

    # Auto-refresh interval for resource lists (seconds)
    refresh_interval: float = 5.0

    # Default number of log lines to show initially
    log_tail_lines: int = 100

    # Bottom panel default height (rows)
    bottom_panel_height: int = 10


# Keybindings are defined in the Textual CSS/bindings system.
# This maps logical actions to their default keys for the help screen.
DEFAULT_KEYBINDINGS: dict[str, str] = {
    "navigate_up": "up",
    "navigate_down": "down",
    "select": "enter",
    "cancel": "escape",
    "cycle_focus": "tab",
    "help": "f1",
    "rename": "f2",
    "search": "f3",
    "inspect": "f4",
    "refresh": "f5",
    "create": "f7",
    "remove": "f8",
    "actions_menu": "f10",
    "toggle_bottom_panel": "ctrl+l",
    "fullscreen_bottom_panel": "ctrl+f",
    "quit": "ctrl+q",
    "start": "s",
    "stop": "t",
    "restart": "r",
    "pause": "p",
    "unpause": "u",
    "exec": "x",
    "logs": "l",
    "pull": "d",
    "multi_select": "space",
}
