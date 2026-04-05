"""Image push form dialog."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult

from podman_tui.widgets.form_dialog import FormDialog, FormField


class ImagePushForm(FormDialog):
    """Form for pushing an image to a registry."""

    def __init__(self, default_reference: str = "") -> None:
        super().__init__("Push Image")
        self._default_reference = default_reference

    def compose_fields(self) -> ComposeResult:
        yield FormField(
            "Image Reference",
            "reference",
            placeholder="e.g. docker.io/myuser/myapp:latest",
            required=True,
            default=self._default_reference,
            help_text="Full reference including registry, repository, and tag",
        )

    def validate(self, values: dict[str, str]) -> str | None:
        ref = values.get("reference", "").strip()
        if not ref:
            return "Image reference is required"
        if ":" not in ref:
            return "Include a tag (e.g. myapp:latest)"
        return None
