"""Abstract base class defining the container runtime backend interface.

All container runtime backends (Podman, Docker) must implement this interface.
Methods are async. Streaming operations return async iterators.
"""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from enum import StrEnum
from typing import Any

from podman_tui.backend.models import (
    Container,
    ContainerCreateConfig,
    Image,
    Network,
    NetworkCreateConfig,
    Pod,
    PodCreateConfig,
    SystemInfo,
    Volume,
    VolumeCreateConfig,
)


class RuntimeType(StrEnum):
    PODMAN = "podman"
    DOCKER = "docker"


class NotSupportedError(Exception):
    """Raised when an operation is not supported by the current runtime.

    For example, pod operations on Docker.
    """


class RuntimeBackend(ABC):
    """Abstract interface for container runtime operations."""

    @property
    @abstractmethod
    def runtime_type(self) -> RuntimeType: ...

    @property
    @abstractmethod
    def supports_pods(self) -> bool: ...

    # ── Containers ──────────────────────────────────────────────

    @abstractmethod
    async def list_containers(self, all: bool = True) -> list[Container]: ...

    @abstractmethod
    async def inspect_container(self, id: str) -> dict[str, Any]: ...

    @abstractmethod
    async def create_container(self, config: ContainerCreateConfig) -> str:
        """Create a container. Returns the container ID."""
        ...

    @abstractmethod
    async def remove_container(self, id: str, *, force: bool = False) -> None: ...

    @abstractmethod
    async def start_container(self, id: str) -> None: ...

    @abstractmethod
    async def stop_container(self, id: str, *, timeout: int = 10) -> None: ...

    @abstractmethod
    async def restart_container(self, id: str, *, timeout: int = 10) -> None: ...

    @abstractmethod
    async def pause_container(self, id: str) -> None: ...

    @abstractmethod
    async def unpause_container(self, id: str) -> None: ...

    @abstractmethod
    def logs_container(
        self, id: str, *, follow: bool = False, tail: int | None = None
    ) -> AsyncGenerator[str]: ...

    @abstractmethod
    def stats_container(
        self, id: str, *, stream: bool = False
    ) -> AsyncGenerator[dict[str, Any]]: ...

    # ── Images ──────────────────────────────────────────────────

    @abstractmethod
    async def list_images(self) -> list[Image]: ...

    @abstractmethod
    async def inspect_image(self, id: str) -> dict[str, Any]: ...

    @abstractmethod
    def pull_image(self, reference: str) -> AsyncGenerator[dict[str, Any]]:
        """Pull an image. Yields progress events."""
        ...

    @abstractmethod
    async def remove_image(self, id: str, *, force: bool = False) -> None: ...

    @abstractmethod
    async def tag_image(self, id: str, repo: str, tag: str) -> None: ...

    @abstractmethod
    async def image_history(self, id: str) -> list[dict[str, Any]]: ...

    # ── Volumes ─────────────────────────────────────────────────

    @abstractmethod
    async def list_volumes(self) -> list[Volume]: ...

    @abstractmethod
    async def inspect_volume(self, name: str) -> dict[str, Any]: ...

    @abstractmethod
    async def create_volume(self, config: VolumeCreateConfig) -> Volume: ...

    @abstractmethod
    async def remove_volume(self, name: str, *, force: bool = False) -> None: ...

    # ── Networks ────────────────────────────────────────────────

    @abstractmethod
    async def list_networks(self) -> list[Network]: ...

    @abstractmethod
    async def inspect_network(self, id: str) -> dict[str, Any]: ...

    @abstractmethod
    async def create_network(self, config: NetworkCreateConfig) -> Network: ...

    @abstractmethod
    async def remove_network(self, id: str, *, force: bool = False) -> None: ...

    @abstractmethod
    async def connect_network(self, network_id: str, container_id: str) -> None: ...

    @abstractmethod
    async def disconnect_network(self, network_id: str, container_id: str) -> None: ...

    # ── Pods (Podman only) ──────────────────────────────────────

    async def list_pods(self) -> list[Pod]:
        raise NotSupportedError("Pods are only supported by Podman")

    async def inspect_pod(self, id: str) -> dict[str, Any]:
        raise NotSupportedError("Pods are only supported by Podman")

    async def create_pod(self, config: PodCreateConfig) -> str:
        raise NotSupportedError("Pods are only supported by Podman")

    async def remove_pod(self, id: str, *, force: bool = False) -> None:
        raise NotSupportedError("Pods are only supported by Podman")

    async def start_pod(self, id: str) -> None:
        raise NotSupportedError("Pods are only supported by Podman")

    async def stop_pod(self, id: str) -> None:
        raise NotSupportedError("Pods are only supported by Podman")

    async def restart_pod(self, id: str) -> None:
        raise NotSupportedError("Pods are only supported by Podman")

    # ── System ──────────────────────────────────────────────────

    @abstractmethod
    async def system_info(self) -> SystemInfo: ...

    @abstractmethod
    async def system_prune(
        self,
        *,
        containers: bool = True,
        images: bool = True,
        volumes: bool = False,
        networks: bool = True,
    ) -> dict[str, Any]:
        """Prune unused resources. Returns summary of reclaimed space."""
        ...

    @abstractmethod
    async def disk_usage(self) -> dict[str, Any]: ...
