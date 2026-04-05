"""Image list and management screen with build, tag, push, and layer inspection."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import json

from textual.app import ComposeResult
from textual.binding import Binding
from textual.widget import Widget
from textual.widgets import Label

from podman_tui.widgets.confirm_dialog import ConfirmDialog
from podman_tui.widgets.resource_table import ResourceTable

IMAGE_COLUMNS = [
    ("repository", "Repository"),
    ("tag", "Tag"),
    ("id", "ID"),
    ("created", "Created"),
    ("size", "Size"),
]


class ImagesScreen(Widget):
    """Image management screen with build, pull, tag, push, and layer inspection."""

    DEFAULT_CSS = """
    ImagesScreen {
        height: 1fr;
        width: 1fr;
    }

    ImagesScreen #screen-title {
        text-style: bold;
        padding: 0 1;
        margin-bottom: 1;
    }

    ImagesScreen #image-hints {
    }
    """

    BINDINGS = [
        Binding("d", "pull", "Pull", show=True),
        Binding("b", "build", "Build", show=True),
        Binding("t", "tag", "Tag", show=True),
        Binding("p", "push", "Push", show=True),
        Binding("h", "history", "Layers", show=True),
        Binding("f4", "inspect", "Inspect", show=True),
        Binding("f8", "remove", "Remove", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Label("Images", id="screen-title")
        yield ResourceTable(
            columns=IMAGE_COLUMNS,
            empty_message="No images found. Press D to pull or B to build.",
            id="image-table",
        )
        yield Label(
            "D=Pull  B=Build  T=Tag  P=Push  H=Layers  F4=Inspect  F8=Remove",
            id="image-hints",
            classes="hints-bar",
        )

    async def on_mount(self) -> None:
        await self.refresh_data()

    async def refresh_data(self) -> None:
        app = self.app
        if not getattr(app, "backend_ready", False):
            return
        try:
            images = await app.backend.list_images()  # type: ignore[attr-defined]
            rows = [
                {
                    "id": img.short_id,
                    "repository": img.repository,
                    "tag": img.tag,
                    "created": (img.created.strftime("%Y-%m-%d %H:%M") if img.created else ""),
                    "size": img.size_human,
                    "_full_id": img.id,
                    "_repo_tag": (
                        f"{img.repository}:{img.tag}" if img.repository != "<none>" else ""
                    ),
                }
                for img in images
            ]
            table = self.query_one("#image-table", ResourceTable)
            table.set_rows(rows, key_field="id")
        except Exception as e:
            self.app.notify(f"Error loading images: {e}", severity="error")

    def _get_selected(self) -> tuple[str | None, str]:
        """Get the selected image's full ID and repo:tag."""
        table = self.query_one("#image-table", ResourceTable)
        key = table.selected_row_key
        if key and key in table._row_data:
            data = table._row_data[key]
            return data.get("_full_id", key), data.get("_repo_tag", "")
        return None, ""

    def _get_selected_id(self) -> str | None:
        img_id, _ = self._get_selected()
        return img_id

    # ── Remove ──────────────────────────────────────────────────

    async def action_remove(self) -> None:
        image_id = self._get_selected_id()
        if not image_id:
            return

        def on_confirm(result: bool | None) -> None:
            if result:
                self.app.call_later(self._do_remove, image_id)

        dialog = ConfirmDialog(
            "Remove Image",
            f"Remove image {image_id[:12]}?",
            force_option=True,
            force_label="Force (even if in use)",
        )
        self.app.push_screen(dialog, on_confirm)

    async def _do_remove(self, image_id: str) -> None:
        try:
            await self.app.backend.remove_image(image_id, force=True)  # type: ignore[attr-defined]
            self.app.notify("Image removed")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    # ── Inspect ─────────────────────────────────────────────────

    async def action_inspect(self) -> None:
        image_id = self._get_selected_id()
        if not image_id:
            return
        try:
            data = await self.app.backend.inspect_image(image_id)  # type: ignore[attr-defined]
            from podman_tui.widgets.bottom_panel import BottomPanel

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            panel.clear()
            panel.show(f"Image: {image_id[:12]}")
            panel.write_line(json.dumps(data, indent=2, default=str))
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    # ── Pull ────────────────────────────────────────────────────

    async def action_pull(self) -> None:
        from podman_tui.forms.image_pull import ImagePullForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(self._do_pull, values["reference"].strip())

        self.app.push_screen(ImagePullForm(), on_result)

    async def _do_pull(self, reference: str) -> None:
        from podman_tui.widgets.bottom_panel import BottomPanel

        panel = self.app.query_one("#bottom-panel", BottomPanel)
        panel.clear()
        panel.show(f"Pulling: {reference}")
        try:
            async for event in self.app.backend.pull_image(reference):  # type: ignore[attr-defined]
                if isinstance(event, dict):
                    # Show id + status + progress for per-layer tracking
                    layer_id = event.get("id", "")
                    status = event.get("stream", event.get("status", ""))
                    progress = event.get("progress", "")
                    if layer_id and status:
                        line = f"{layer_id}: {status}"
                        if progress:
                            line += f" {progress}"
                        panel.write_line(line)
                    elif status:
                        panel.write_line(str(status).rstrip())
                else:
                    panel.write_line(str(event))
            self.app.notify(f"Pulled: {reference}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error pulling image: {e}", severity="error")

    # ── Build ───────────────────────────────────────────────────

    async def action_build(self) -> None:
        from podman_tui.forms.image_build import ImageBuildForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(self._do_build, values)

        self.app.push_screen(ImageBuildForm(), on_result)

    async def _do_build(self, values: dict[str, str]) -> None:
        from podman_tui.backend.cli_fallback import CLIFallback
        from podman_tui.forms.parsing import parse_kv_pairs
        from podman_tui.widgets.bottom_panel import BottomPanel

        panel = self.app.query_one("#bottom-panel", BottomPanel)
        panel.clear()
        tag = values.get("tag", "").strip()
        panel.show(f"Building: {tag or 'image'}")

        try:
            runtime_type = self.app.backend.runtime_type  # type: ignore[attr-defined]
            cli = CLIFallback(runtime_type)
            build_args = parse_kv_pairs(values.get("build_args", ""))

            async for line in cli.build_image(
                values["context_path"].strip(),
                containerfile=values.get("containerfile", "").strip(),
                tag=tag,
                build_args=build_args if build_args else None,
                target=values.get("target", "").strip(),
                no_cache=values.get("no_cache", "") == "True",
            ):
                panel.write_line(line)
            self.app.notify(f"Build complete: {tag or 'image'}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Build error: {e}", severity="error")
            panel.write_line(f"\n[Build failed: {e}]")

    # ── Tag ─────────────────────────────────────────────────────

    async def action_tag(self) -> None:
        image_id, repo_tag = self._get_selected()
        if not image_id:
            return

        from podman_tui.forms.image_tag import ImageTagForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(
                self._do_tag,
                image_id,
                values["repo"].strip(),
                values["tag"].strip(),
            )

        self.app.push_screen(ImageTagForm(current_name=repo_tag), on_result)

    async def _do_tag(self, image_id: str, repo: str, tag: str) -> None:
        try:
            await self.app.backend.tag_image(image_id, repo, tag)  # type: ignore[attr-defined]
            self.app.notify(f"Tagged: {repo}:{tag}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error tagging: {e}", severity="error")

    # ── Push ────────────────────────────────────────────────────

    async def action_push(self) -> None:
        image_id, repo_tag = self._get_selected()
        if not image_id:
            return

        from podman_tui.forms.image_push import ImagePushForm

        def on_result(values: dict[str, str] | None) -> None:
            if values is None:
                return
            self.app.call_later(self._do_push, values["reference"].strip())

        self.app.push_screen(ImagePushForm(default_reference=repo_tag), on_result)

    async def _do_push(self, reference: str) -> None:
        from podman_tui.backend.cli_fallback import CLIFallback
        from podman_tui.widgets.bottom_panel import BottomPanel

        panel = self.app.query_one("#bottom-panel", BottomPanel)
        panel.clear()
        panel.show(f"Pushing: {reference}")

        try:
            runtime_type = self.app.backend.runtime_type  # type: ignore[attr-defined]
            cli = CLIFallback(runtime_type)
            async for line in cli.push_image(reference):
                panel.write_line(line)
            self.app.notify(f"Pushed: {reference}")
        except Exception as e:
            self.app.notify(f"Push error: {e}", severity="error")
            panel.write_line(f"\n[Push failed: {e}]")

    # ── Layer History ───────────────────────────────────────────

    async def action_history(self) -> None:
        image_id, repo_tag = self._get_selected()
        if not image_id:
            return
        try:
            history = await self.app.backend.image_history(image_id)  # type: ignore[attr-defined]
            from podman_tui.widgets.bottom_panel import BottomPanel
            from podman_tui.widgets.layer_viewer import format_layer_history

            panel = self.app.query_one("#bottom-panel", BottomPanel)
            panel.clear()
            panel.show(f"Layers: {repo_tag or image_id[:12]}")
            panel.write_line(format_layer_history(history))
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")
