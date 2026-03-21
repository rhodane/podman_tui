"""Entry point for podman-tui."""

from __future__ import annotations

import click

from podman_tui.app import PodmanTUI
from podman_tui.config import AppConfig


@click.command()
@click.option(
    "--runtime",
    type=click.Choice(["podman", "docker"], case_sensitive=False),
    default=None,
    help="Container runtime to use (default: auto-detect, prefers Podman)",
)
@click.version_option(package_name="podman-tui")
def main(runtime: str | None) -> None:
    """Terminal UI for managing Podman and Docker containers."""
    config = AppConfig(runtime=runtime)
    app = PodmanTUI(config=config)
    app.run()


if __name__ == "__main__":
    main()
