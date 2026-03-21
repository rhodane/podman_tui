"""Reusable resource list/table widget."""

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.message import Message
from textual.widget import Widget
from textual.widgets import DataTable, Label


class ResourceTable(Widget):
    """A data table for displaying container runtime resources.

    Configurable columns and rows. Used by all resource screens
    (containers, images, volumes, networks, pods).
    """

    DEFAULT_CSS = """
    ResourceTable {
        height: 1fr;
    }

    ResourceTable DataTable {
        height: 1fr;
    }

    ResourceTable #empty-message {
        text-align: center;
        margin-top: 3;
        color: $text-muted;
    }
    """

    class RowSelected(Message):
        """Posted when a row is highlighted/selected."""

        def __init__(self, row_key: str, row_data: dict[str, Any]) -> None:
            super().__init__()
            self.row_key = row_key
            self.row_data = row_data

    class RowActivated(Message):
        """Posted when a row is activated (Enter pressed)."""

        def __init__(self, row_key: str, row_data: dict[str, Any]) -> None:
            super().__init__()
            self.row_key = row_key
            self.row_data = row_data

    def __init__(
        self,
        columns: list[tuple[str, str]],  # (key, display_label)
        empty_message: str = "No resources found",
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._columns = columns
        self._empty_message = empty_message
        self._row_data: dict[str, dict[str, Any]] = {}

    def compose(self) -> ComposeResult:
        table = DataTable(id="resource-data-table", cursor_type="row")
        yield table
        yield Label(self._empty_message, id="empty-message")

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        for key, label in self._columns:
            table.add_column(label, key=key)
        self._update_empty_state()

    def set_rows(self, rows: list[dict[str, Any]], key_field: str = "id") -> None:
        """Replace all rows in the table.

        Each row dict should have keys matching column keys plus a key_field for identification.
        """
        table = self.query_one(DataTable)
        table.clear()
        self._row_data.clear()

        for row in rows:
            row_key = str(row.get(key_field, ""))
            cells = [str(row.get(col_key, "")) for col_key, _ in self._columns]
            table.add_row(*cells, key=row_key)
            self._row_data[row_key] = row

        self._update_empty_state()

    def _update_empty_state(self) -> None:
        table = self.query_one(DataTable)
        empty_label = self.query_one("#empty-message", Label)
        has_rows = table.row_count > 0
        table.display = has_rows
        empty_label.display = not has_rows

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key and event.row_key.value in self._row_data:
            self.post_message(
                self.RowSelected(event.row_key.value, self._row_data[event.row_key.value])
            )

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        if event.row_key and event.row_key.value in self._row_data:
            self.post_message(
                self.RowActivated(event.row_key.value, self._row_data[event.row_key.value])
            )

    @property
    def selected_row_key(self) -> str | None:
        table = self.query_one(DataTable)
        if table.cursor_row is not None:
            # Use coordinate API to get the row key
            cursor = table.cursor_coordinate
            if cursor is not None:
                key = table.coordinate_to_cell_key(cursor).row_key
                return key.value
        return None

    @property
    def row_count(self) -> int:
        return self.query_one(DataTable).row_count
