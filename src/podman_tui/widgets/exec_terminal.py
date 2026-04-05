"""Embedded terminal widget for container exec sessions.

Uses podman/docker exec via CLI fallback with PTY support.
Since Textual doesn't have a built-in terminal emulator, this widget
captures output from a non-interactive exec and displays it in a RichLog.
For fully interactive sessions, it launches an external terminal.
"""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import asyncio
import shutil
from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widget import Widget
from textual.widgets import Input, Label, RichLog


class ExecTerminal(Widget):
    """A pseudo-terminal widget for running commands inside containers.

    Supports two modes:
    - Inline: captures command output and displays in a RichLog
    - External: launches a real terminal emulator for interactive sessions
    """

    DEFAULT_CSS = """
    ExecTerminal {
        height: 1fr;
    }

    ExecTerminal #exec-toolbar {
        height: 1;
        dock: top;
        background: $panel;
        padding: 0 1;
    }

    ExecTerminal #exec-toolbar Label {
        margin-right: 2;
    }

    ExecTerminal #exec-input-bar {
        height: 1;
        background: $boost;
    }

    ExecTerminal #exec-input-bar Input {
        width: 1fr;
        border: none;
        height: 1;
        padding: 0;
        background: $boost;
    }

    ExecTerminal #exec-prompt {
        width: 3;
        color: $success;
        height: 1;
    }

    ExecTerminal RichLog {
        height: 1fr;
    }
    """

    BINDINGS = [
        Binding("ctrl+d", "close_session", "Close", show=True),
    ]

    def __init__(self, container_id: str, container_name: str = "", **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._container_id = container_id
        self._container_name = container_name or container_id[:12]
        self._process: asyncio.subprocess.Process | None = None
        self._runtime_binary: str = ""

    def compose(self) -> ComposeResult:
        with Horizontal(id="exec-toolbar"):
            yield Label(f"Exec: {self._container_name}", id="exec-title")
            yield Label("[Ctrl+D to close]", id="exec-hint")
        with Horizontal(id="exec-input-bar"):
            yield Label("$", id="exec-prompt")
            yield Input(
                placeholder="Enter command...",
                id="exec-input",
            )
        yield RichLog(highlight=True, markup=False, wrap=True, id="exec-output")

    async def on_mount(self) -> None:
        # Detect runtime binary
        for binary in ("podman", "docker"):
            if shutil.which(binary):
                self._runtime_binary = binary
                break
        if not self._runtime_binary:
            self._write_output("[Error: No container runtime CLI found]")
            return
        self._write_output(
            f"Connected to {self._container_name}. Type commands below or press Ctrl+D to close."
        )
        self.query_one("#exec-input", Input).focus()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "exec-input":
            return
        command = event.value.strip()
        if not command:
            return
        event.input.value = ""
        self._write_output(f"$ {command}")
        await self._run_command(command)

    async def _run_command(self, command: str) -> None:
        """Run a command inside the container and stream output."""
        if not self._runtime_binary:
            self._write_output("[Error: No runtime CLI]")
            return

        try:
            proc = await asyncio.create_subprocess_exec(
                self._runtime_binary,
                "exec",
                self._container_id,
                "/bin/sh",
                "-c",
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
            assert proc.stdout is not None
            async for line in proc.stdout:
                self._write_output(line.decode().rstrip("\n"))
            await proc.wait()
            if proc.returncode and proc.returncode != 0:
                self._write_output(f"[exit code: {proc.returncode}]")
        except Exception as e:
            self._write_output(f"[Error: {e}]")

    def _write_output(self, text: str) -> None:
        log = self.query_one("#exec-output", RichLog)
        log.write(text)
        log.scroll_end(animate=False)

    def action_close_session(self) -> None:
        """Close the exec session."""
        if self._process and self._process.returncode is None:
            self._process.terminate()
        self._write_output("[Session closed]")

    async def launch_interactive(self) -> None:
        """Launch a fully interactive exec session in an external terminal.

        Detects available terminal emulators and opens one.
        """
        terminals = [
            ("kitty", ["kitty", "--"]),
            ("alacritty", ["alacritty", "-e"]),
            ("wezterm", ["wezterm", "start", "--"]),
            ("gnome-terminal", ["gnome-terminal", "--"]),
            ("xterm", ["xterm", "-e"]),
        ]

        term_cmd: list[str] | None = None
        for name, cmd_prefix in terminals:
            if shutil.which(name):
                term_cmd = cmd_prefix
                break

        if not term_cmd:
            self._write_output("[No terminal emulator found. Install kitty, alacritty, or xterm.]")
            return

        exec_cmd = [
            self._runtime_binary,
            "exec",
            "-it",
            self._container_id,
            "/bin/bash",
        ]
        full_cmd = [*term_cmd, *exec_cmd]

        try:
            # Launch detached — don't wait for it
            await asyncio.create_subprocess_exec(
                *full_cmd,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
                start_new_session=True,
            )
            self._write_output("[Launched interactive session in external terminal]")
        except Exception as e:
            self._write_output(f"[Error launching terminal: {e}]")

    def on_unmount(self) -> None:
        if self._process and self._process.returncode is None:
            self._process.terminate()
