"""Image tag form dialog."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult

from podman_tui.widgets.form_dialog import FormDialog, FormField


class ImageTagForm(FormDialog):
    """Form for tagging an image."""

    def __init__(self, current_name: str = "") -> None:
        super().__init__("Tag Image")
        self._current_name = current_name

    def compose_fields(self) -> ComposeResult:
        yield FormField(
            "Repository",
            "repo",
            placeholder="e.g. docker.io/myuser/myapp",
            required=True,
            help_text=f"Current: {self._current_name}" if self._current_name else "",
        )
        yield FormField(
            "Tag",
            "tag",
            placeholder="e.g. latest, v1.0",
            required=True,
            default="latest",
        )

    def validate(self, values: dict[str, str]) -> str | None:
        if not values.get("repo", "").strip():
            return "Repository is required"
        if not values.get("tag", "").strip():
            return "Tag is required"
        return None
