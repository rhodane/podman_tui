"""Image list and management screen."""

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
    """Main image management screen."""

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
        height: 1;
        dock: bottom;
        padding: 0 1;
        color: $text-muted;
    }
    """

    BINDINGS = [
        Binding("d", "pull", "Pull Image", show=True),
        Binding("f4", "inspect", "Inspect", show=True),
        Binding("f8", "remove", "Remove", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Label("Images", id="screen-title")
        yield ResourceTable(
            columns=IMAGE_COLUMNS,
            empty_message="No images found. Press D to pull one.",
            id="image-table",
        )
        yield Label("D=Pull  F4=Inspect  F8=Remove", id="image-hints")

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
                    "created": img.created.strftime("%Y-%m-%d %H:%M") if img.created else "",
                    "size": img.size_human,
                    "_full_id": img.id,
                }
                for img in images
            ]
            table = self.query_one("#image-table", ResourceTable)
            table.set_rows(rows, key_field="id")
        except Exception as e:
            self.app.notify(f"Error loading images: {e}", severity="error")

    def _get_selected_id(self) -> str | None:
        table = self.query_one("#image-table", ResourceTable)
        key = table.selected_row_key
        if key and key in table._row_data:
            return table._row_data[key].get("_full_id", key)
        return None

    async def action_remove(self) -> None:
        image_id = self._get_selected_id()
        if not image_id:
            return

        def on_confirm(result: bool) -> None:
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
                # Show progress events
                if isinstance(event, dict):
                    stream = event.get("stream", event.get("status", ""))
                    if stream:
                        panel.write_line(str(stream).rstrip())
                else:
                    panel.write_line(str(event))
            self.app.notify(f"Pulled: {reference}")
            await self.refresh_data()
        except Exception as e:
            self.app.notify(f"Error pulling image: {e}", severity="error")
