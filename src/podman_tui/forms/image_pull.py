"""Image pull form dialog."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult

from podman_tui.widgets.form_dialog import FormDialog, FormField


class ImagePullForm(FormDialog):
    """Form for pulling an image."""

    def __init__(self) -> None:
        super().__init__("Pull Image")

    def compose_fields(self) -> ComposeResult:
        yield FormField(
            "Image Reference",
            "reference",
            placeholder="e.g. docker.io/library/nginx:latest",
            required=True,
            help_text="registry/repository:tag or repository:tag",
        )

    def validate(self, values: dict[str, str]) -> str | None:
        if not values.get("reference", "").strip():
            return "Image reference is required"
        return None
