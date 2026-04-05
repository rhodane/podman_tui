"""Prune dialog for cleaning up unused resources."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Label


class PruneDialog(ModalScreen[bool]):
    """Modal dialog for pruning unused container resources.

    Returns True if prune was executed, False/None if cancelled.
    """

    DEFAULT_CSS = """
    PruneDialog {
        align: center middle;
    }

    PruneDialog #prune-container {
        width: 60;
        height: auto;
        max-height: 22;
        background: $surface;
        border: thick $border;
        padding: 1 2;
    }

    PruneDialog #prune-title {
        text-style: bold;
        margin-bottom: 1;
        text-align: center;
    }

    PruneDialog #prune-description {
        margin-bottom: 1;
        color: $text-muted;
    }

    PruneDialog Checkbox {
        margin-bottom: 0;
    }

    PruneDialog #prune-buttons {
        height: 3;
        align: right middle;
        margin-top: 1;
    }

    PruneDialog Button {
        margin-left: 1;
    }

    PruneDialog #prune-result {
        margin-top: 1;
        color: $success;
        display: none;
    }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="prune-container"):
            yield Label("Prune Resources", id="prune-title")
            yield Label(
                "Select which unused resources to remove:",
                id="prune-description",
            )
            yield Checkbox("Stopped containers", id="prune-containers", value=True)
            yield Checkbox("Dangling images (untagged)", id="prune-images", value=True)
            yield Checkbox("All unused images (not just dangling)", id="prune-all-images")
            yield Checkbox("Unused volumes", id="prune-volumes")
            yield Checkbox("Unused networks", id="prune-networks", value=True)
            yield Label("", id="prune-result")
            with Horizontal(id="prune-buttons"):
                yield Button("Cancel", variant="default", id="prune-cancel")
                yield Button("Prune", variant="error", id="prune-execute")

    def on_mount(self) -> None:
        self.query_one("#prune-cancel").focus()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "prune-cancel":
            self.dismiss(False)
        elif event.button.id == "prune-execute":
            await self._execute_prune()

    async def _execute_prune(self) -> None:
        prune_containers = self.query_one("#prune-containers", Checkbox).value
        prune_images = self.query_one("#prune-images", Checkbox).value
        prune_all_images = self.query_one("#prune-all-images", Checkbox).value
        prune_volumes = self.query_one("#prune-volumes", Checkbox).value
        prune_networks = self.query_one("#prune-networks", Checkbox).value

        if not any(
            [
                prune_containers,
                prune_images,
                prune_all_images,
                prune_volumes,
                prune_networks,
            ]
        ):
            self.app.notify("Nothing selected to prune", severity="warning")
            return

        result_label = self.query_one("#prune-result", Label)
        result_label.update("Pruning...")
        result_label.display = True

        # Disable buttons during prune
        self.query_one("#prune-execute", Button).disabled = True

        try:
            backend = self.app.backend  # type: ignore[attr-defined]
            result = await backend.system_prune(
                containers=prune_containers,
                images=prune_images or prune_all_images,
                volumes=prune_volumes,
                networks=prune_networks,
            )

            # Parse result to show reclaimed space
            reclaimed = 0
            if isinstance(result, dict):
                reclaimed = result.get("ReclaimedSpace", 0)
                # Also sum up from individual sections
                for section in (
                    "ContainerPruneReports",
                    "ImagePruneReports",
                    "VolumePruneReports",
                    "NetworkPruneReports",
                ):
                    reports = result.get(section, [])
                    if isinstance(reports, list):
                        for r in reports:
                            if isinstance(r, dict):
                                reclaimed += r.get("Size", 0)

            if reclaimed > 0:
                if reclaimed < 1024 * 1024:
                    size_str = f"{reclaimed / 1024:.1f}KB"
                elif reclaimed < 1024 * 1024 * 1024:
                    size_str = f"{reclaimed / (1024 * 1024):.1f}MB"
                else:
                    size_str = f"{reclaimed / (1024 * 1024 * 1024):.2f}GB"
                result_label.update(f"Prune complete. Reclaimed: {size_str}")
            else:
                result_label.update("Prune complete.")

            self.app.notify("Prune complete")

            # Change Cancel to Close, remove Prune button
            self.query_one("#prune-cancel", Button).label = "Close"
            self.query_one("#prune-execute", Button).display = False
            # Will dismiss True when they click Close
            self._pruned = True

        except Exception as e:
            result_label.update(f"Error: {e}")
            self.query_one("#prune-execute", Button).disabled = False
            self.app.notify(f"Prune error: {e}", severity="error")

    _pruned: bool = False

    def key_escape(self) -> None:
        self.dismiss(self._pruned)
