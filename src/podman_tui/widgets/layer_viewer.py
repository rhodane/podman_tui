"""Image layer history viewer."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from typing import Any


def _format_layer_size(size: int | float) -> str:
    if size < 1024:
        return f"{size:.0f}B"
    elif size < 1024 * 1024:
        return f"{size / 1024:.1f}KB"
    elif size < 1024 * 1024 * 1024:
        return f"{size / (1024 * 1024):.1f}MB"
    else:
        return f"{size / (1024 * 1024 * 1024):.2f}GB"


def _truncate(text: str, max_len: int = 80) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def format_layer_history(history: list[dict[str, Any]]) -> str:
    """Format image history into a readable layer stack.

    Returns a string suitable for display in a RichLog.
    """
    if not history:
        return "No layer history available."

    lines: list[str] = []
    lines.append("Layer History (newest first)")
    lines.append("=" * 78)
    lines.append("")

    for i, layer in enumerate(history):
        layer_id = layer.get("Id", layer.get("id", ""))
        short_id = layer_id[:12] if layer_id else "<missing>"

        size = layer.get("Size", layer.get("size", 0))
        size_str = _format_layer_size(size) if size else "0B"

        created_by = layer.get("CreatedBy", layer.get("createdBy", layer.get("comment", "")))
        created_by = created_by.strip()

        # Clean up common prefixes
        if created_by.startswith("/bin/sh -c #(nop)"):
            created_by = created_by[len("/bin/sh -c #(nop)") :].strip()
        elif created_by.startswith("/bin/sh -c "):
            created_by = "RUN " + created_by[len("/bin/sh -c ") :]

        tags = layer.get("Tags") or []
        tag_str = f"  [{', '.join(tags)}]" if tags else ""

        # Layer number and visual bar
        bar_width = min(40, max(1, int(size / (1024 * 1024)))) if size else 0
        bar = "█" * bar_width if bar_width > 0 else "░"

        lines.append(f"  Layer {i}: {short_id}  {size_str:>10s}{tag_str}")
        lines.append(f"    {bar}")
        lines.append(f"    {_truncate(created_by, 72)}")
        lines.append("")

    total_size = sum(layer.get("Size", layer.get("size", 0)) for layer in history)
    lines.append(f"Total: {len(history)} layers, {_format_layer_size(total_size)}")

    return "\n".join(lines)
