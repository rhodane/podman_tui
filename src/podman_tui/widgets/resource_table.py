"""Reusable resource list/table widget with search/filter support."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.message import Message
from textual.widget import Widget
from textual.widgets import DataTable, Label

from podman_tui.widgets.search_bar import SearchBar


class ResourceTable(Widget):
    """A data table for displaying container runtime resources.

    Configurable columns and rows. Used by all resource screens.
    Supports inline search/filter via F3.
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

    BINDINGS = [
        Binding("f3", "toggle_search", "Search", show=True),
    ]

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
        self._all_rows: list[dict[str, Any]] = []
        self._key_field: str = "id"
        self._filter_query: str = ""

    def compose(self) -> ComposeResult:
        yield SearchBar(id="resource-search-bar")
        table: DataTable[str] = DataTable(id="resource-data-table", cursor_type="row")
        yield table
        yield Label(self._empty_message, id="empty-message")

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        for key, label in self._columns:
            table.add_column(label, key=key)
        self._update_empty_state()

    def set_rows(self, rows: list[dict[str, Any]], key_field: str = "id") -> None:
        """Replace all rows in the table."""
        self._all_rows = rows
        self._key_field = key_field
        self._apply_filter()

    def _apply_filter(self) -> None:
        """Update the table in place, preserving selection and avoiding flash."""
        table = self.query_one(DataTable)

        # Save current selection
        saved_key = self.selected_row_key

        # Build new visible row set
        query = self._filter_query.lower()
        new_rows: dict[str, list[str]] = {}
        new_row_data: dict[str, dict[str, Any]] = {}

        for row in self._all_rows:
            if query:
                match = any(
                    query in str(row.get(col_key, "")).lower() for col_key, _ in self._columns
                )
                if not match:
                    continue
            row_key = str(row.get(self._key_field, ""))
            cells = [str(row.get(col_key, "")) for col_key, _ in self._columns]
            new_rows[row_key] = cells
            new_row_data[row_key] = row

        old_keys = set(self._row_data.keys())
        new_keys = set(new_rows.keys())

        # Remove rows no longer present
        for key in old_keys - new_keys:
            table.remove_row(key)

        # Update existing rows in place
        for key in old_keys & new_keys:
            for (col_key, _), cell_value in zip(self._columns, new_rows[key], strict=False):
                table.update_cell(key, col_key, cell_value)

        # Add new rows
        for key in new_keys - old_keys:
            table.add_row(*new_rows[key], key=key)

        self._row_data = new_row_data

        # Restore selection
        if saved_key and saved_key in new_keys:
            try:
                row_index = table.get_row_index(saved_key)
                table.move_cursor(row=row_index)
            except Exception:
                pass

        self._update_empty_state()

        # Update search bar count
        try:
            search_bar = self.query_one("#resource-search-bar", SearchBar)
            search_bar.update_count(len(new_rows), len(self._all_rows))
        except Exception:
            pass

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

    def on_search_bar_filter_changed(self, message: SearchBar.FilterChanged) -> None:
        self._filter_query = message.query
        self._apply_filter()

    def on_search_bar_dismissed(self, message: SearchBar.Dismissed) -> None:
        # Return focus to the data table
        self.query_one(DataTable).focus()

    def action_toggle_search(self) -> None:
        search_bar = self.query_one("#resource-search-bar", SearchBar)
        if search_bar.has_class("visible"):
            search_bar.hide()
            self.query_one(DataTable).focus()
        else:
            search_bar.show()

    @property
    def selected_row_key(self) -> str | None:
        table = self.query_one(DataTable)
        if table.row_count == 0:
            return None
        try:
            cursor = table.cursor_coordinate
            if cursor is not None:
                key = table.coordinate_to_cell_key(cursor).row_key
                return key.value
        except Exception:
            pass
        return None

    @property
    def row_count(self) -> int:
        return self.query_one(DataTable).row_count
