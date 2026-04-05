"""Connection layer for container runtime sockets.

Handles runtime detection, socket connection, and HTTP transport
over Unix domain sockets. Designed to be extended for remote (SSH)
connections in the future.
"""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from podman_tui.backend.base import RuntimeType


@dataclass
class ConnectionConfig:
    """Configuration for connecting to a container runtime."""

    runtime: RuntimeType
    socket_path: str
    # Future: remote host fields
    # host: str = ""
    # user: str = ""
    # ssh_key: str = ""

    @property
    def base_url(self) -> str:
        """HTTP base URL for the Unix socket connection.

        With httpx UDS transport, the hostname is ignored (traffic goes through
        the socket), but we still need a valid http:// URL. The API version
        prefix is included in the path.
        """
        if self.runtime == RuntimeType.PODMAN:
            return "http://localhost/v5.0.0"
        return "http://localhost/v1.47"


@dataclass
class Connection:
    """Manages an HTTP connection to a container runtime socket."""

    config: ConnectionConfig
    _client: httpx.AsyncClient | None = field(default=None, repr=False)

    @property
    def runtime_type(self) -> RuntimeType:
        return self.config.runtime

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            transport = httpx.AsyncHTTPTransport(uds=self.config.socket_path)
            self._client = httpx.AsyncClient(
                transport=transport,
                base_url=self.config.base_url,
                timeout=httpx.Timeout(30.0, connect=5.0),
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def ping(self) -> bool:
        """Check if the runtime is reachable."""
        try:
            resp = await self.client.get("/_ping")
            return resp.status_code == 200
        except httpx.ConnectError, httpx.TimeoutException, OSError:
            return False


def _find_podman_socket() -> str | None:
    """Find the Podman socket path."""
    # Rootless: $XDG_RUNTIME_DIR/podman/podman.sock
    xdg_runtime = os.environ.get("XDG_RUNTIME_DIR")
    if xdg_runtime:
        path = Path(xdg_runtime) / "podman" / "podman.sock"
        if path.exists():
            return str(path)

    # Rootful fallback
    rootful = Path("/run/podman/podman.sock")
    if rootful.exists():
        return str(rootful)

    return None


def _find_docker_socket() -> str | None:
    """Find the Docker socket path."""
    path = Path("/var/run/docker.sock")
    if path.exists():
        return str(path)
    return None


def detect_runtime(preferred: RuntimeType | None = None) -> ConnectionConfig:
    """Detect available container runtimes and return a connection config.

    If preferred is specified and available, use it. Otherwise auto-detect
    with Podman taking priority.

    Raises RuntimeError if no runtime is found.
    """
    if preferred == RuntimeType.PODMAN or preferred is None:
        socket = _find_podman_socket()
        if socket:
            return ConnectionConfig(runtime=RuntimeType.PODMAN, socket_path=socket)

    if preferred == RuntimeType.DOCKER or preferred is None:
        socket = _find_docker_socket()
        if socket:
            return ConnectionConfig(runtime=RuntimeType.DOCKER, socket_path=socket)

    # If preferred runtime socket not found, check CLI availability as last resort
    if preferred == RuntimeType.PODMAN and shutil.which("podman"):
        # Podman might need its socket started: suggest `systemctl --user start podman.socket`
        raise RuntimeError(
            "Podman is installed but the socket is not available. "
            "Start it with: systemctl --user start podman.socket"
        )

    if preferred == RuntimeType.DOCKER and shutil.which("docker"):
        raise RuntimeError(
            "Docker is installed but the socket is not available. "
            "Ensure the Docker daemon is running."
        )

    raise RuntimeError(
        "No container runtime found. Install Podman or Docker and ensure "
        "the socket is running.\n"
        "  Podman: systemctl --user start podman.socket\n"
        "  Docker: sudo systemctl start docker"
    )
