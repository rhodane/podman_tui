# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for podman-tui single-file binary."""

import importlib
import os

# Locate the textual package for data collection
textual_path = os.path.dirname(importlib.import_module("textual").__file__)

a = Analysis(
    ["src/podman_tui/__main__.py"],
    pathex=["src"],
    datas=[
        ("src/podman_tui/styles/app.tcss", "podman_tui/styles"),
    ],
    hiddenimports=[
        # Screens (lazily imported from app.py and cross-screen references)
        "podman_tui.screens.containers",
        "podman_tui.screens.images",
        "podman_tui.screens.volumes",
        "podman_tui.screens.networks",
        "podman_tui.screens.pods",
        "podman_tui.screens.system",
        "podman_tui.screens.help",
        "podman_tui.screens.prune",
        # Forms (lazily imported from screens)
        "podman_tui.forms.container_create",
        "podman_tui.forms.image_pull",
        "podman_tui.forms.image_build",
        "podman_tui.forms.image_push",
        "podman_tui.forms.image_tag",
        "podman_tui.forms.volume_create",
        "podman_tui.forms.network_create",
        "podman_tui.forms.pod_create",
        "podman_tui.forms.parsing",
        # Widgets (lazily imported from screens)
        "podman_tui.widgets.bottom_panel",
        "podman_tui.widgets.stats_bar",
        "podman_tui.widgets.layer_viewer",
        # Backend (lazily imported)
        "podman_tui.backend.cli_fallback",
    ],
    collect_submodules=["textual"],
    collect_data=["textual"],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="podman-tui",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)
