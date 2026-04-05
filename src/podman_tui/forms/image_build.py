"""Image build form dialog."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Checkbox

from podman_tui.widgets.form_dialog import FormDialog, FormField


class ImageBuildForm(FormDialog):
    """Form for building an image from a Containerfile."""

    def __init__(self) -> None:
        super().__init__("Build Image")

    def compose_fields(self) -> ComposeResult:
        yield FormField(
            "Context Path",
            "context_path",
            placeholder="e.g. /home/user/myproject or .",
            required=True,
            help_text="Directory containing the build context",
        )
        yield FormField(
            "Containerfile",
            "containerfile",
            placeholder="Containerfile or Dockerfile (auto-detected if empty)",
            help_text="Path relative to context, or absolute",
        )
        yield FormField(
            "Tag",
            "tag",
            placeholder="e.g. myapp:latest",
            help_text="Name and optional tag for the image",
        )
        yield FormField(
            "Build Arguments",
            "build_args",
            placeholder="e.g. VERSION=1.0, DEBUG=true",
            help_text="KEY=VALUE pairs, comma-separated",
        )
        yield FormField(
            "Target Stage",
            "target",
            placeholder="e.g. builder",
            help_text="For multi-stage builds, build up to this stage",
        )
        yield Checkbox("No cache", id="no_cache")

    def validate(self, values: dict[str, str]) -> str | None:
        if not values.get("context_path", "").strip():
            return "Context path is required"
        return None
