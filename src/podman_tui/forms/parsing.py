"""Shared parsing utilities for form field values."""

# podman-tui — Terminal UI for managing Podman and Docker containers.
# Copyright (C) 2025 Beura Childs III <trey.childs@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import shlex

from podman_tui.backend.models import (
    ContainerCreateConfig,
    MountInfo,
    NetworkCreateConfig,
    PodCreateConfig,
    PortMapping,
    VolumeCreateConfig,
)


def parse_kv_pairs(text: str) -> dict[str, str]:
    """Parse 'key=value, key2=value2' into a dict."""
    result: dict[str, str] = {}
    if not text.strip():
        return result
    for pair in text.split(","):
        pair = pair.strip()
        if "=" in pair:
            key, _, value = pair.partition("=")
            result[key.strip()] = value.strip()
    return result


def parse_ports(text: str) -> list[PortMapping]:
    """Parse '8080:80, 443:443/tcp' into PortMapping list."""
    result: list[PortMapping] = []
    if not text.strip():
        return result
    for pair in text.split(","):
        pair = pair.strip()
        if not pair:
            continue
        # Handle protocol suffix
        protocol = "tcp"
        if "/" in pair:
            pair, protocol = pair.rsplit("/", 1)
        host_str, _, container_str = pair.partition(":")
        result.append(
            PortMapping(
                host_port=int(host_str.strip()),
                container_port=int(container_str.strip()),
                protocol=protocol,
            )
        )
    return result


def parse_command(text: str) -> list[str]:
    """Parse a command string into a list, respecting basic quoting."""
    if not text.strip():
        return []
    return shlex.split(text)


def parse_mounts(text: str) -> list[MountInfo]:
    """Parse 'source:dest, source:dest:ro' into MountInfo list."""
    result: list[MountInfo] = []
    if not text.strip():
        return result
    for entry in text.split(","):
        entry = entry.strip()
        if not entry:
            continue
        parts = entry.split(":")
        if len(parts) < 2:
            continue
        source = parts[0].strip()
        destination = parts[1].strip()
        read_only = len(parts) > 2 and parts[2].strip().lower() == "ro"
        # Determine mount type: paths starting with / are binds, otherwise volume
        mount_type = "bind" if source.startswith("/") else "volume"
        result.append(
            MountInfo(
                type=mount_type,
                source=source,
                destination=destination,
                read_only=read_only,
            )
        )
    return result


def parse_memory_string(mem: str) -> int | None:
    """Parse a memory string like '512m' or '1g' into bytes."""
    mem = mem.strip().lower()
    if not mem:
        return None
    multipliers = {"k": 1024, "m": 1024 * 1024, "g": 1024 * 1024 * 1024}
    if mem[-1] in multipliers:
        try:
            return int(float(mem[:-1]) * multipliers[mem[-1]])
        except ValueError:
            return None
    try:
        return int(mem)
    except ValueError:
        return None


def container_config_from_form(values: dict[str, str]) -> ContainerCreateConfig:
    """Build a ContainerCreateConfig from form field values."""
    # Parse entrypoint
    entrypoint_text = values.get("entrypoint", "").strip()
    entrypoint = shlex.split(entrypoint_text) if entrypoint_text else None

    # Parse CPU/memory limits
    cpu_text = values.get("cpu_limit", "").strip()
    cpu_limit = float(cpu_text) if cpu_text else None

    mem_text = values.get("memory_limit", "").strip()
    memory_limit = parse_memory_string(mem_text) if mem_text else None

    return ContainerCreateConfig(
        image=values["image"].strip(),
        name=values.get("name", "").strip(),
        command=parse_command(values.get("command", "")),
        entrypoint=entrypoint,
        ports=parse_ports(values.get("ports", "")),
        env=parse_kv_pairs(values.get("env", "")),
        labels=parse_kv_pairs(values.get("labels", "")),
        mounts=parse_mounts(values.get("mounts", "")),
        network=values.get("network", "").strip(),
        hostname=values.get("hostname", "").strip(),
        working_dir=values.get("working_dir", "").strip(),
        user=values.get("user", "").strip(),
        restart_policy=values.get("restart_policy", "").strip() or "no",
        cpu_limit=cpu_limit,
        memory_limit=memory_limit,
        privileged=values.get("privileged", "") == "True",
        pod=values.get("pod", "").strip(),
    )


def volume_config_from_form(values: dict[str, str]) -> VolumeCreateConfig:
    """Build a VolumeCreateConfig from form field values."""
    return VolumeCreateConfig(
        name=values.get("name", "").strip(),
        driver=values.get("driver", "").strip() or "local",
        labels=parse_kv_pairs(values.get("labels", "")),
        options=parse_kv_pairs(values.get("options", "")),
    )


def network_config_from_form(values: dict[str, str]) -> NetworkCreateConfig:
    """Build a NetworkCreateConfig from form field values."""
    return NetworkCreateConfig(
        name=values["name"].strip(),
        driver=values.get("driver", "").strip() or "bridge",
        subnet=values.get("subnet", "").strip(),
        gateway=values.get("gateway", "").strip(),
        labels=parse_kv_pairs(values.get("labels", "")),
        internal=values.get("internal", "") == "True",
        ipv6_enabled=values.get("ipv6_enabled", "") == "True",
    )


def pod_config_from_form(values: dict[str, str]) -> PodCreateConfig:
    """Build a PodCreateConfig from form field values."""
    dns_text = values.get("dns", "").strip()
    dns = [s.strip() for s in dns_text.split(",") if s.strip()] if dns_text else []

    return PodCreateConfig(
        name=values["name"].strip(),
        ports=parse_ports(values.get("ports", "")),
        labels=parse_kv_pairs(values.get("labels", "")),
        dns=dns,
        hostname=values.get("hostname", "").strip(),
    )
