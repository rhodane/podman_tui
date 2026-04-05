# podman-tui

A fast, keyboard-driven terminal UI for managing Podman and Docker containers.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue.svg)](https://www.python.org/downloads/)

<!-- TODO: Add screenshot — run `podman-tui`, resize terminal to ~120x40, screenshot the containers view -->

## Why This Exists

Podman Desktop is Electron-heavy, crash-prone, and overkill when you just need to manage a few containers. I wanted something that:

- Runs entirely in the terminal — works over SSH, inside tmux, on headless servers
- Starts instantly and stays out of the way
- Covers the operations I actually use daily: lifecycle, logs, exec, stats, image builds
- Is keyboard-driven with no mouse required

podman-tui is that tool. It auto-detects whether Podman or Docker is available and talks directly to the container runtime API over its Unix socket.

## Features

- **Container lifecycle** — start, stop, restart, pause, unpause, remove
- **Streaming logs** — follow mode, timestamp toggle, search/filter, line count
- **Exec into containers** — inline command execution or launch in external terminal
- **Live stats** — real-time CPU, memory, network I/O, block I/O, PIDs
- **Image management** — pull, build from Containerfile, tag, push, layer history
- **Volumes and networks** — create, inspect, remove
- **Pod management** — create, start, stop, restart, remove (Podman only)
- **System dashboard** — runtime info, disk usage, resource pruning
- **Search and filter** — filter any resource list in real time
- **Auto-refresh** — live resource counts in the sidebar, configurable refresh interval
- **Collapsible bottom panel** — fullscreen-capable drawer for logs, exec, and stats
- **Auto-detection** — finds Podman or Docker automatically (prefers Podman)

## Platform Support

| Platform | Status | Notes |
|----------|--------|-------|
| Linux | Full support | Podman or Docker via Unix socket |
| macOS | Full support | Podman Machine or Docker Desktop |
| Windows | Partial | Requires Podman Machine or Docker Desktop with WSL2 |

The primary communication channel is the container runtime's Unix socket. Ensure the Podman or Docker socket is accessible to your user.

## Installation

### From PyPI

```bash
pip install podman-tui
```

### Pre-built Binary

Download the latest binary for your platform from the [Releases page](https://gitlab.com/treychilds-public/podman_tui/-/releases).

```bash
chmod +x podman-tui-linux-x86_64
./podman-tui-linux-x86_64
```

### From Source

```bash
git clone https://gitlab.com/treychilds-public/podman_tui.git
cd podman_tui
poetry install
poetry run podman-tui
```

## Usage

```bash
# Auto-detect runtime (prefers Podman)
podman-tui

# Force a specific runtime
podman-tui --runtime podman
podman-tui --runtime docker
```

### Podman Socket Setup

If the Podman socket isn't running, start it first:

```bash
# Rootless (recommended)
systemctl --user start podman.socket

# Rootful
sudo systemctl start podman.socket
```

## Keyboard Shortcuts

### Global

| Key | Action |
|-----|--------|
| Ctrl+Q | Quit |
| F1 | Help screen |
| F2 | About / license info |
| F5 | Refresh current view |
| Tab | Cycle focus (sidebar / content / panel) |
| Ctrl+L | Toggle bottom panel |
| Ctrl+F | Fullscreen bottom panel |

### Navigation

| Key | Action |
|-----|--------|
| Up/Down | Navigate list items / sidebar |
| Enter | Select / confirm / open detail |
| Escape | Cancel / close dialog / close panel |

### Resource Lists

| Key | Action |
|-----|--------|
| F3 | Search / filter |
| F4 | Inspect selected resource |
| F7 | Create new resource |
| F8 | Remove selected resource |

### Containers

| Key | Action |
|-----|--------|
| S | Start |
| T | Stop |
| R | Restart |
| P | Pause |
| U | Unpause |
| L | View logs (streaming) |
| X | Exec into container |
| I | View live stats |

### Images

| Key | Action |
|-----|--------|
| D | Pull (download) image |
| B | Build from Containerfile |
| T | Tag image |
| P | Push to registry |
| H | View layer history |

### Pods (Podman Only)

| Key | Action |
|-----|--------|
| S | Start pod |
| T | Stop pod |
| R | Restart pod |

### System

| Key | Action |
|-----|--------|
| P | Prune unused resources |

### Bottom Panel (Logs/Exec)

| Key | Action |
|-----|--------|
| F | Toggle follow mode |
| T | Toggle timestamps |
| Ctrl+S | Search within logs |
| C | Clear output |
| Ctrl+D | Close exec session |

## Authors

- **Beura "Trey" Childs III** — creator and maintainer
- **Claude** (Anthropic) — AI co-author

## License

This project is licensed under the GNU General Public License v3.0. See [LICENCE.txt](LICENCE.txt) for details.
