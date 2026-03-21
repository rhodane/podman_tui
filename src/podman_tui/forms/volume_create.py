"""Volume create form dialog."""

from __future__ import annotations

from textual.app import ComposeResult

from podman_tui.widgets.form_dialog import FormDialog, FormField


class VolumeCreateForm(FormDialog):
    """Form for creating a new volume."""

    def __init__(self) -> None:
        super().__init__("Create Volume")

    def compose_fields(self) -> ComposeResult:
        yield FormField(
            "Name",
            "name",
            placeholder="Optional volume name (auto-generated if empty)",
        )
        yield FormField(
            "Driver",
            "driver",
            placeholder="local",
            default="local",
        )
        yield FormField(
            "Labels",
            "labels",
            placeholder="e.g. env=prod, team=backend",
            help_text="key=value pairs, comma-separated",
        )
        yield FormField(
            "Driver Options",
            "options",
            placeholder="e.g. type=tmpfs, device=tmpfs",
            help_text="key=value pairs, comma-separated",
        )

    def validate(self, values: dict[str, str]) -> str | None:
        return None
