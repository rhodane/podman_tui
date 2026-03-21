"""Backend abstraction for container runtimes."""

from podman_tui.backend.base import NotSupportedError, RuntimeBackend, RuntimeType
from podman_tui.backend.connection import Connection, ConnectionConfig, detect_runtime
from podman_tui.backend.models import (
    Container,
    Image,
    Network,
    Pod,
    PortMapping,
    SystemInfo,
    Volume,
)

__all__ = [
    "Connection",
    "ConnectionConfig",
    "Container",
    "Image",
    "Network",
    "NotSupportedError",
    "Pod",
    "PortMapping",
    "RuntimeBackend",
    "RuntimeType",
    "SystemInfo",
    "Volume",
    "detect_runtime",
]
