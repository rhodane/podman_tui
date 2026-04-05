"""Podman runtime backend implementation.

Communicates with the Podman REST API via Unix socket.
"""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

import httpx

from podman_tui.backend.base import RuntimeBackend, RuntimeType
from podman_tui.backend.connection import Connection
from podman_tui.backend.models import (
    Container,
    ContainerCreateConfig,
    ContainerState,
    Image,
    Network,
    NetworkCreateConfig,
    Pod,
    PodContainerSummary,
    PodCreateConfig,
    PodState,
    PortMapping,
    ResourceCounts,
    Subnet,
    SystemInfo,
    Volume,
    VolumeCreateConfig,
)


def _parse_datetime(value: str | int | float | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=UTC)
    try:
        # Podman returns ISO 8601 timestamps
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError, AttributeError:
        return None


def _parse_ports(ports_data: list[dict[str, Any]] | None) -> list[PortMapping]:
    if not ports_data:
        return []
    result = []
    for p in ports_data:
        result.append(
            PortMapping(
                host_ip=p.get("host_ip", p.get("hostIP", "0.0.0.0")),
                host_port=p.get("host_port", p.get("hostPort", 0)),
                container_port=p.get("container_port", p.get("containerPort", 0)),
                protocol=p.get("protocol", "tcp"),
            )
        )
    return result


def _parse_state(state: str | None) -> ContainerState:
    if not state:
        return ContainerState.UNKNOWN
    try:
        return ContainerState(state.lower())
    except ValueError:
        return ContainerState.UNKNOWN


class PodmanBackend(RuntimeBackend):
    """Podman runtime backend using the Podman REST API."""

    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    @property
    def runtime_type(self) -> RuntimeType:
        return RuntimeType.PODMAN

    @property
    def supports_pods(self) -> bool:
        return True

    def _url(self, path: str) -> str:
        return path

    async def _get(self, path: str, **params: Any) -> Any:
        resp = await self._conn.client.get(self._url(path), params=params)
        resp.raise_for_status()
        return resp.json()

    async def _post(self, path: str, *, json: Any = None, **params: Any) -> httpx.Response:
        resp = await self._conn.client.post(self._url(path), json=json, params=params)
        resp.raise_for_status()
        return resp

    async def _delete(self, path: str, **params: Any) -> httpx.Response:
        resp = await self._conn.client.delete(self._url(path), params=params)
        resp.raise_for_status()
        return resp

    # ── Containers ──────────────────────────────────────────────

    async def list_containers(self, all: bool = True) -> list[Container]:
        data = await self._get("/libpod/containers/json", all=str(all).lower())
        if not data:
            return []
        containers = []
        for c in data:
            containers.append(
                Container(
                    id=c.get("Id", ""),
                    name=(
                        c.get("Names", [""])[0]
                        if isinstance(c.get("Names"), list)
                        else c.get("Name", "")
                    ),
                    image=c.get("Image", ""),
                    image_id=c.get("ImageID", ""),
                    state=_parse_state(c.get("State")),
                    status=c.get("Status", c.get("State", "")),
                    created=_parse_datetime(c.get("Created")),
                    ports=_parse_ports(c.get("Ports")),
                    labels=c.get("Labels") or {},
                    networks=(
                        list((c.get("Networks") or {}).keys())
                        if isinstance(c.get("Networks"), dict)
                        else []
                    ),
                    command=[str(x) for x in (c.get("Command") or []) if x is not None],
                    pid=c.get("Pid", 0),
                    pod_id=c.get("Pod", ""),
                )
            )
        return containers

    async def inspect_container(self, id: str) -> dict[str, Any]:
        result: dict[str, Any] = await self._get(f"/libpod/containers/{id}/json")
        return result

    async def create_container(self, config: ContainerCreateConfig) -> str:
        body: dict[str, Any] = {"image": config.image}
        if config.name:
            body["name"] = config.name
        if config.command:
            body["command"] = config.command
        if config.entrypoint is not None:
            body["entrypoint"] = config.entrypoint
        if config.env:
            body["env"] = config.env
        if config.labels:
            body["labels"] = config.labels
        if config.hostname:
            body["hostname"] = config.hostname
        if config.working_dir:
            body["work_dir"] = config.working_dir
        if config.user:
            body["user"] = config.user
        if config.restart_policy:
            body["restart_policy"] = config.restart_policy
        if config.ports:
            body["portmappings"] = [
                {
                    "host_ip": p.host_ip,
                    "host_port": p.host_port,
                    "container_port": p.container_port,
                    "protocol": p.protocol,
                }
                for p in config.ports
            ]
        if config.mounts:
            body["mounts"] = [
                {
                    "Type": m.type,
                    "Source": m.source,
                    "Destination": m.destination,
                    "ReadOnly": m.read_only,
                }
                for m in config.mounts
            ]
        if config.network:
            body["netns"] = {"nsmode": config.network}
        if config.pod:
            body["pod"] = config.pod
        if config.cpu_limit is not None:
            body["resource_limits"] = body.get("resource_limits", {})
            body["resource_limits"]["cpu"] = {"quota": int(config.cpu_limit * 100000)}
        if config.memory_limit is not None:
            body["resource_limits"] = body.get("resource_limits", {})
            body["resource_limits"]["memory"] = {"limit": config.memory_limit}
        if config.privileged:
            body["privileged"] = True

        resp = await self._post("/libpod/containers/create", json=body)
        result: dict[str, Any] = resp.json()
        return str(result.get("Id", ""))

    async def remove_container(self, id: str, *, force: bool = False) -> None:
        await self._delete(f"/libpod/containers/{id}", force=str(force).lower())

    async def start_container(self, id: str) -> None:
        await self._post(f"/libpod/containers/{id}/start")

    async def stop_container(self, id: str, *, timeout: int = 10) -> None:
        await self._post(f"/libpod/containers/{id}/stop", timeout=timeout)

    async def restart_container(self, id: str, *, timeout: int = 10) -> None:
        await self._post(f"/libpod/containers/{id}/restart", timeout=timeout)

    async def pause_container(self, id: str) -> None:
        await self._post(f"/libpod/containers/{id}/pause")

    async def unpause_container(self, id: str) -> None:
        await self._post(f"/libpod/containers/{id}/unpause")

    async def logs_container(
        self, id: str, *, follow: bool = False, tail: int | None = None
    ) -> AsyncGenerator[str]:
        params: dict[str, Any] = {
            "follow": str(follow).lower(),
            "stdout": "true",
            "stderr": "true",
        }
        if tail is not None:
            params["tail"] = str(tail)

        async with self._conn.client.stream(
            "GET", self._url(f"/libpod/containers/{id}/logs"), params=params
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                yield line

    async def stats_container(
        self, id: str, *, stream: bool = False
    ) -> AsyncGenerator[dict[str, Any]]:
        params = {"stream": str(stream).lower()}
        if stream:
            async with self._conn.client.stream(
                "GET", self._url(f"/libpod/containers/{id}/stats"), params=params
            ) as resp:
                resp.raise_for_status()
                import json

                async for line in resp.aiter_lines():
                    if line.strip():
                        yield json.loads(line)
        else:
            data = await self._get(f"/libpod/containers/{id}/stats", stream="false")
            yield data

    # ── Images ──────────────────────────────────────────────────

    async def list_images(self) -> list[Image]:
        data = await self._get("/libpod/images/json")
        if not data:
            return []
        return [
            Image(
                id=img.get("Id", ""),
                repo_tags=img.get("RepoTags") or [],
                repo_digests=img.get("RepoDigests") or [],
                created=_parse_datetime(img.get("Created")),
                size=img.get("Size", 0),
                labels=img.get("Labels") or {},
                parent_id=img.get("ParentId", ""),
            )
            for img in data
        ]

    async def inspect_image(self, id: str) -> dict[str, Any]:
        result: dict[str, Any] = await self._get(f"/libpod/images/{id}/json")
        return result

    async def pull_image(self, reference: str) -> AsyncGenerator[dict[str, Any]]:
        import json

        async with self._conn.client.stream(
            "POST", self._url("/libpod/images/pull"), params={"reference": reference}
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.strip():
                    yield json.loads(line)

    async def remove_image(self, id: str, *, force: bool = False) -> None:
        await self._delete(f"/libpod/images/{id}", force=str(force).lower())

    async def tag_image(self, id: str, repo: str, tag: str) -> None:
        await self._post(f"/libpod/images/{id}/tag", repo=repo, tag=tag)

    async def image_history(self, id: str) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = await self._get(f"/libpod/images/{id}/history")
        return result

    # ── Volumes ─────────────────────────────────────────────────

    async def list_volumes(self) -> list[Volume]:
        data = await self._get("/libpod/volumes/json")
        if not data:
            return []
        return [
            Volume(
                name=v.get("Name", ""),
                driver=v.get("Driver", "local"),
                mountpoint=v.get("Mountpoint", ""),
                created=_parse_datetime(v.get("CreatedAt")),
                labels=v.get("Labels") or {},
                options=v.get("Options") or {},
                scope=v.get("Scope", "local"),
            )
            for v in data
        ]

    async def inspect_volume(self, name: str) -> dict[str, Any]:
        result: dict[str, Any] = await self._get(f"/libpod/volumes/{name}/json")
        return result

    async def create_volume(self, config: VolumeCreateConfig) -> Volume:
        body: dict[str, Any] = {}
        if config.name:
            body["Name"] = config.name
        if config.driver != "local":
            body["Driver"] = config.driver
        if config.labels:
            body["Labels"] = config.labels
        if config.options:
            body["Options"] = config.options

        resp = await self._post("/libpod/volumes/create", json=body)
        v = resp.json()
        return Volume(
            name=v.get("Name", ""),
            driver=v.get("Driver", "local"),
            mountpoint=v.get("Mountpoint", ""),
            created=_parse_datetime(v.get("CreatedAt")),
            labels=v.get("Labels") or {},
        )

    async def remove_volume(self, name: str, *, force: bool = False) -> None:
        await self._delete(f"/libpod/volumes/{name}", force=str(force).lower())

    # ── Networks ────────────────────────────────────────────────

    async def list_networks(self) -> list[Network]:
        data = await self._get("/libpod/networks/json")
        if not data:
            return []
        networks = []
        for n in data:
            subnets = []
            for s in n.get("subnets") or []:
                subnets.append(
                    Subnet(
                        subnet=s.get("subnet", ""),
                        gateway=s.get("gateway", ""),
                    )
                )
            networks.append(
                Network(
                    id=n.get("id", n.get("Id", "")),
                    name=n.get("name", n.get("Name", "")),
                    driver=n.get("driver", n.get("Driver", "bridge")),
                    subnets=subnets,
                    scope=n.get("Scope", "local"),
                    internal=n.get("internal", False),
                    ipv6_enabled=n.get("ipv6_enabled", False),
                    labels=n.get("labels") or n.get("Labels") or {},
                )
            )
        return networks

    async def inspect_network(self, id: str) -> dict[str, Any]:
        result: dict[str, Any] = await self._get(f"/libpod/networks/{id}/json")
        return result

    async def create_network(self, config: NetworkCreateConfig) -> Network:
        body: dict[str, Any] = {"name": config.name}
        if config.driver != "bridge":
            body["driver"] = config.driver
        if config.subnet or config.gateway:
            subnet_entry: dict[str, str] = {}
            if config.subnet:
                subnet_entry["subnet"] = config.subnet
            if config.gateway:
                subnet_entry["gateway"] = config.gateway
            body["subnets"] = [subnet_entry]
        if config.labels:
            body["labels"] = config.labels
        if config.internal:
            body["internal"] = True
        if config.ipv6_enabled:
            body["ipv6_enabled"] = True

        resp = await self._post("/libpod/networks/create", json=body)
        n = resp.json()
        subnets = [
            Subnet(subnet=s.get("subnet", ""), gateway=s.get("gateway", ""))
            for s in (n.get("subnets") or [])
        ]
        return Network(
            id=n.get("id", ""),
            name=n.get("name", ""),
            driver=n.get("driver", "bridge"),
            subnets=subnets,
            labels=n.get("labels") or {},
        )

    async def remove_network(self, id: str, *, force: bool = False) -> None:
        await self._delete(f"/libpod/networks/{id}", force=str(force).lower())

    async def connect_network(self, network_id: str, container_id: str) -> None:
        await self._post(
            f"/libpod/networks/{network_id}/connect",
            json={"container": container_id},
        )

    async def disconnect_network(self, network_id: str, container_id: str) -> None:
        await self._post(
            f"/libpod/networks/{network_id}/disconnect",
            json={"container": container_id},
        )

    # ── Pods ────────────────────────────────────────────────────

    async def list_pods(self) -> list[Pod]:
        data = await self._get("/libpod/pods/json")
        if not data:
            return []
        pods = []
        for p in data:
            containers = [
                PodContainerSummary(
                    id=c.get("Id", ""),
                    name=c.get("Name", ""),
                    state=_parse_state(c.get("State")),
                )
                for c in (p.get("Containers") or [])
            ]
            status_str = p.get("Status", "Created")
            try:
                status = PodState(status_str)
            except ValueError:
                status = PodState.CREATED
            pods.append(
                Pod(
                    id=p.get("Id", ""),
                    name=p.get("Name", ""),
                    status=status,
                    created=_parse_datetime(p.get("Created")),
                    labels=p.get("Labels") or {},
                    containers=containers,
                    infra_id=p.get("InfraId", ""),
                )
            )
        return pods

    async def inspect_pod(self, id: str) -> dict[str, Any]:
        result: dict[str, Any] = await self._get(f"/libpod/pods/{id}/json")
        return result

    async def create_pod(self, config: PodCreateConfig) -> str:
        body: dict[str, Any] = {"name": config.name}
        if config.labels:
            body["labels"] = config.labels
        if config.ports:
            body["portmappings"] = [
                {
                    "host_ip": p.host_ip,
                    "host_port": p.host_port,
                    "container_port": p.container_port,
                    "protocol": p.protocol,
                }
                for p in config.ports
            ]
        if config.dns:
            body["dns_server"] = config.dns
        if config.hostname:
            body["hostname"] = config.hostname

        resp = await self._post("/libpod/pods/create", json=body)
        result: dict[str, Any] = resp.json()
        return str(result.get("Id", ""))

    async def remove_pod(self, id: str, *, force: bool = False) -> None:
        await self._delete(f"/libpod/pods/{id}", force=str(force).lower())

    async def start_pod(self, id: str) -> None:
        await self._post(f"/libpod/pods/{id}/start")

    async def stop_pod(self, id: str) -> None:
        await self._post(f"/libpod/pods/{id}/stop")

    async def restart_pod(self, id: str) -> None:
        await self._post(f"/libpod/pods/{id}/restart")

    # ── System ──────────────────────────────────────────────────

    async def system_info(self) -> SystemInfo:
        data = await self._get("/libpod/info")
        host = data.get("host", {})
        store = data.get("store", {})
        registries = data.get("registries", {})
        search_registries = registries.get("search", []) if isinstance(registries, dict) else []

        # Count resources
        containers = await self.list_containers(all=True)
        images = await self.list_images()
        volumes = await self.list_volumes()
        networks = await self.list_networks()
        pods = await self.list_pods()

        running = sum(1 for c in containers if c.is_running)
        return SystemInfo(
            runtime_type="podman",
            runtime_version=host.get("Version", {}).get("Version", ""),
            os=host.get("os", ""),
            kernel=host.get("kernel", ""),
            arch=host.get("arch", ""),
            storage_driver=store.get("graphDriverName", ""),
            root_dir=store.get("graphRoot", ""),
            registries=search_registries,
            resource_counts=ResourceCounts(
                containers_running=running,
                containers_stopped=len(containers) - running,
                containers_total=len(containers),
                images=len(images),
                volumes=len(volumes),
                networks=len(networks),
                pods=len(pods),
            ),
        )

    async def system_prune(
        self,
        *,
        containers: bool = True,
        images: bool = True,
        volumes: bool = False,
        networks: bool = True,
    ) -> dict[str, Any]:
        params: dict[str, str] = {}
        if volumes:
            params["volumes"] = "true"
        resp = await self._post("/libpod/system/prune", **params)
        result: dict[str, Any] = resp.json()
        return result

    async def disk_usage(self) -> dict[str, Any]:
        result: dict[str, Any] = await self._get("/libpod/system/df")
        return result
