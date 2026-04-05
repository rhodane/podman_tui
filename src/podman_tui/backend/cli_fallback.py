"""CLI subprocess wrapper for operations that are easier via CLI.

Used as a fallback when the socket API is impractical (e.g., building
images with a local build context).
"""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import asyncio
import shutil
from collections.abc import AsyncIterator

from podman_tui.backend.base import RuntimeType


class CLIFallback:
    """Wraps podman/docker CLI commands as async operations with streaming output."""

    def __init__(self, runtime: RuntimeType) -> None:
        self.runtime = runtime
        self._binary = self._find_binary()

    def _find_binary(self) -> str:
        name = self.runtime.value
        binary = shutil.which(name)
        if not binary:
            raise FileNotFoundError(f"{name} CLI not found in PATH")
        return binary

    async def _run(self, *args: str) -> tuple[int, str, str]:
        """Run a CLI command and return (returncode, stdout, stderr)."""
        proc = await asyncio.create_subprocess_exec(
            self._binary,
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        return proc.returncode or 0, stdout.decode(), stderr.decode()

    async def _stream(self, *args: str) -> AsyncIterator[str]:
        """Run a CLI command and stream stdout line by line."""
        proc = await asyncio.create_subprocess_exec(
            self._binary,
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        assert proc.stdout is not None
        async for line in proc.stdout:
            yield line.decode().rstrip("\n")
        await proc.wait()
        if proc.returncode != 0:
            assert proc.stderr is not None
            stderr = await proc.stderr.read()
            raise RuntimeError(f"{self._binary} {' '.join(args)} failed: {stderr.decode()}")

    async def build_image(
        self,
        context_path: str,
        *,
        containerfile: str = "",
        tag: str = "",
        build_args: dict[str, str] | None = None,
        target: str = "",
        no_cache: bool = False,
    ) -> AsyncIterator[str]:
        """Build an image from a Containerfile, streaming build output."""
        args = ["build"]
        if containerfile:
            args.extend(["-f", containerfile])
        if tag:
            args.extend(["-t", tag])
        if build_args:
            for k, v in build_args.items():
                args.extend(["--build-arg", f"{k}={v}"])
        if target:
            args.extend(["--target", target])
        if no_cache:
            args.append("--no-cache")
        args.append(context_path)

        async for line in self._stream(*args):
            yield line

    async def push_image(self, reference: str) -> AsyncIterator[str]:
        """Push an image, streaming progress output."""
        async for line in self._stream("push", reference):
            yield line

    async def exec_interactive(
        self, container_id: str, command: list[str] | None = None
    ) -> tuple[str, list[str]]:
        """Return the binary and args needed for interactive exec.

        The caller (terminal widget) should spawn this as a PTY subprocess.
        """
        cmd = command or ["/bin/bash"]
        return self._binary, ["exec", "-it", container_id, *cmd]

    async def version(self) -> str:
        """Get the CLI version string."""
        _rc, stdout, _ = await self._run("--version")
        return stdout.strip()
