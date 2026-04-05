"""Shared data models for container runtime resources.

These models normalize differences between Podman and Docker API responses
into a unified representation used throughout the UI.
"""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class ContainerState(StrEnum):
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    RESTARTING = "restarting"
    REMOVING = "removing"
    EXITED = "exited"
    DEAD = "dead"
    UNKNOWN = "unknown"


class PodState(StrEnum):
    CREATED = "Created"
    RUNNING = "Running"
    STOPPED = "Stopped"
    EXITED = "Exited"
    DEAD = "Dead"
    DEGRADED = "Degraded"
    ERROR = "Error"


class PortMapping(BaseModel):
    host_ip: str = "0.0.0.0"
    host_port: int
    container_port: int
    protocol: str = "tcp"

    def __str__(self) -> str:
        return f"{self.host_ip}:{self.host_port}->{self.container_port}/{self.protocol}"


class MountInfo(BaseModel):
    type: str  # bind, volume, tmpfs
    source: str
    destination: str
    read_only: bool = False


class Container(BaseModel):
    id: str
    name: str
    image: str
    image_id: str = ""
    state: ContainerState = ContainerState.UNKNOWN
    status: str = ""  # Human-readable status string (e.g., "Up 2 hours")
    created: datetime | None = None
    ports: list[PortMapping] = Field(default_factory=list)
    labels: dict[str, str] = Field(default_factory=dict)
    mounts: list[MountInfo] = Field(default_factory=list)
    networks: list[str] = Field(default_factory=list)
    command: list[str] = Field(default_factory=list)
    pid: int = 0
    pod_id: str = ""

    @property
    def short_id(self) -> str:
        return self.id[:12]

    @property
    def is_running(self) -> bool:
        return self.state == ContainerState.RUNNING

    @property
    def ports_display(self) -> str:
        return ", ".join(str(p) for p in self.ports)


class Image(BaseModel):
    id: str
    repo_tags: list[str] = Field(default_factory=list)
    repo_digests: list[str] = Field(default_factory=list)
    created: datetime | None = None
    size: int = 0
    labels: dict[str, str] = Field(default_factory=dict)
    parent_id: str = ""

    @property
    def short_id(self) -> str:
        return self.id[:12]

    @property
    def repository(self) -> str:
        if not self.repo_tags:
            return "<none>"
        tag = self.repo_tags[0]
        return tag.rsplit(":", 1)[0] if ":" in tag else tag

    @property
    def tag(self) -> str:
        if not self.repo_tags:
            return "<none>"
        tag = self.repo_tags[0]
        return tag.rsplit(":", 1)[1] if ":" in tag else "latest"

    @property
    def size_human(self) -> str:
        if self.size < 1024:
            return f"{self.size}B"
        elif self.size < 1024 * 1024:
            return f"{self.size / 1024:.1f}KB"
        elif self.size < 1024 * 1024 * 1024:
            return f"{self.size / (1024 * 1024):.1f}MB"
        else:
            return f"{self.size / (1024 * 1024 * 1024):.2f}GB"


class Volume(BaseModel):
    name: str
    driver: str = "local"
    mountpoint: str = ""
    created: datetime | None = None
    labels: dict[str, str] = Field(default_factory=dict)
    options: dict[str, str] = Field(default_factory=dict)
    scope: str = "local"


class Subnet(BaseModel):
    subnet: str
    gateway: str = ""


class Network(BaseModel):
    id: str
    name: str
    driver: str = "bridge"
    subnets: list[Subnet] = Field(default_factory=list)
    scope: str = "local"
    internal: bool = False
    ipv6_enabled: bool = False
    labels: dict[str, str] = Field(default_factory=dict)

    @property
    def short_id(self) -> str:
        return self.id[:12]

    @property
    def subnet_display(self) -> str:
        return ", ".join(s.subnet for s in self.subnets)

    @property
    def gateway_display(self) -> str:
        return ", ".join(s.gateway for s in self.subnets if s.gateway)


class PodContainerSummary(BaseModel):
    id: str
    name: str
    state: ContainerState = ContainerState.UNKNOWN


class Pod(BaseModel):
    id: str
    name: str
    status: PodState = PodState.CREATED
    created: datetime | None = None
    labels: dict[str, str] = Field(default_factory=dict)
    containers: list[PodContainerSummary] = Field(default_factory=list)
    infra_id: str = ""

    @property
    def short_id(self) -> str:
        return self.id[:12]

    @property
    def num_containers(self) -> int:
        return len(self.containers)


class ResourceCounts(BaseModel):
    containers_running: int = 0
    containers_stopped: int = 0
    containers_total: int = 0
    images: int = 0
    volumes: int = 0
    networks: int = 0
    pods: int = 0


class SystemInfo(BaseModel):
    runtime_type: str = ""
    runtime_version: str = ""
    os: str = ""
    kernel: str = ""
    arch: str = ""
    storage_driver: str = ""
    root_dir: str = ""
    registries: list[str] = Field(default_factory=list)
    resource_counts: ResourceCounts = Field(default_factory=ResourceCounts)


class ContainerCreateConfig(BaseModel):
    """Configuration for creating a new container."""

    image: str
    name: str = ""
    command: list[str] = Field(default_factory=list)
    entrypoint: list[str] | None = None
    ports: list[PortMapping] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    labels: dict[str, str] = Field(default_factory=dict)
    mounts: list[MountInfo] = Field(default_factory=list)
    network: str = ""
    hostname: str = ""
    working_dir: str = ""
    user: str = ""
    restart_policy: str = ""  # no, always, on-failure, unless-stopped
    cpu_limit: float | None = None  # CPUs (e.g., 1.5)
    memory_limit: int | None = None  # bytes
    privileged: bool = False
    pod: str = ""  # Podman only


class VolumeCreateConfig(BaseModel):
    name: str = ""
    driver: str = "local"
    labels: dict[str, str] = Field(default_factory=dict)
    options: dict[str, str] = Field(default_factory=dict)


class NetworkCreateConfig(BaseModel):
    name: str
    driver: str = "bridge"
    subnet: str = ""
    gateway: str = ""
    labels: dict[str, str] = Field(default_factory=dict)
    internal: bool = False
    ipv6_enabled: bool = False


class PodCreateConfig(BaseModel):
    name: str
    labels: dict[str, str] = Field(default_factory=dict)
    ports: list[PortMapping] = Field(default_factory=list)
    dns: list[str] = Field(default_factory=list)
    hostname: str = ""
