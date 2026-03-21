# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**podman-tui** is a terminal-based UI (TUI) for managing containers, images, volumes, networks, and pods — similar to Podman Desktop but running entirely in the terminal. It targets both Podman and Docker runtimes with comprehensive feature coverage.

- Python >=3.14,<4.0 — managed with Poetry 2.x
- TUI framework: Textual (CSS-like styling, widget composition, snapshot testing)
- Backend: Hybrid — Podman REST API via Unix socket (primary), CLI subprocess fallback for build/push/exec

## Build & Development Commands

```bash
poetry install                              # Install dependencies
poetry run podman-tui                       # Run the application
poetry run podman-tui --runtime podman      # Force a specific runtime
poetry run pytest                           # Run all tests
poetry run pytest tests/test_models.py      # Run a single test file
poetry run pytest -k test_short_id          # Run a specific test by name
poetry run ruff check .                     # Lint
poetry run ruff check --fix .               # Lint with auto-fix
poetry run ruff format .                    # Format
poetry run mypy src/                        # Type checking
```

## Architecture

### Backend abstraction (`src/podman_tui/backend/`)

- `base.py` — `RuntimeBackend` ABC defining the contract all runtimes implement. Pod operations have default implementations that raise `NotSupportedError` (Docker doesn't support pods).
- `models.py` — Pydantic models normalizing Podman/Docker API differences into unified types (`Container`, `Image`, `Volume`, `Network`, `Pod`, `SystemInfo`, plus `*CreateConfig` types for creation including `MountInfo` for volume/bind mounts).
- `connection.py` — `Connection` wraps an httpx `AsyncClient` with Unix socket transport. `detect_runtime()` auto-detects available runtimes (Podman preferred). Designed for future remote/SSH extension.
- `podman.py` — `PodmanBackend` implementing the full `RuntimeBackend` interface against the Podman libpod REST API.
- `cli_fallback.py` — `CLIFallback` for operations better suited to CLI (image build with context, push, interactive exec).

All backend methods are `async`. Streaming operations (logs, stats, build, pull) return `AsyncIterator`.

### UI layer

- `app.py` — `PodmanTUI(App)` main Textual app. Composes sidebar + content area + bottom panel + footer. Handles runtime initialization on mount, sidebar navigation via `on_sidebar_section_selected()`, auto-refresh timer for active screen + sidebar count badges.
- `widgets/` — Reusable widgets:
  - `Sidebar` — navigation with count badges, hides pods for Docker
  - `ResourceTable` — generic DataTable wrapper used by all resource screens
  - `BottomPanel` — collapsible/fullscreen drawer with three modes: `SIMPLE` (raw text), `LOGS` (LogViewer with follow/search/timestamps), `EXEC` (ExecTerminal)
  - `LogViewer` — streaming log viewer with follow toggle, timestamp toggle, search/filter, line count. Manages an async stream task.
  - `ExecTerminal` — pseudo-terminal for running commands inside containers. Inline mode (command + output in RichLog) and external terminal launch for interactive sessions.
  - `StatsBar` — real-time container stats display (CPU, memory, network I/O, block I/O, PIDs) with streaming updates.
  - `ConfirmDialog` — modal with optional force checkbox
  - `FormDialog` / `FormField` — reusable modal form base with validation, error display, and field composition
- `screens/` — Per-resource content screens. `ContainersScreen` has the richest action set (start/stop/restart/pause/unpause/logs/exec/stats/inspect/create/remove).
- `forms/` — Create form dialogs for each resource type + `parsing.py` (shared utilities: `parse_kv_pairs`, `parse_ports`, `parse_mounts`, `parse_memory_string`, `*_config_from_form` builders).
- `styles/app.tcss` — Textual CSS styles.

### Navigation and keybindings

Arrow keys + function key shortcuts (not vim-style). Sidebar: Up/Down + Enter. Content: F-keys for actions (F4=Inspect, F5=Refresh, F7=Create, F8=Remove), letter keys for container/pod lifecycle (S=Start, T=Stop, R=Restart, P=Pause, U=Unpause, L=Logs, X=Exec, I=Stats). Ctrl+L toggles bottom panel, Ctrl+F fullscreens it.

### Key patterns

- Resource screens follow a consistent pattern: `compose()` yields title + `ResourceTable` + hints label. `refresh_data()` fetches from backend and calls `table.set_rows()`. Actions use `_get_selected_id()` to get the full resource ID from the table's internal `_row_data`.
- Destructive actions go through `ConfirmDialog` with a callback that calls `call_later()` to perform the async operation.
- The `BottomPanel` has three content modes: `show()` for simple text, `show_logs()` for streaming log viewer, `show_exec()` for exec terminal. Switching modes cleans up the previous mode's resources.
- Form dialogs return `dict[str, str] | None`. The screen's `_do_create()` method converts these via `*_config_from_form()` helpers in `forms/parsing.py` and calls the backend.
- Streaming operations (logs, stats) are managed as `asyncio.Task`s that are cancelled on unmount or mode switch.

## Lint configuration

Ruff with `RUF012` ignored (Textual uses mutable class attributes for `BINDINGS`, `SECTIONS`, etc. by design).
