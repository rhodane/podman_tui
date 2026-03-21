"""Tests for stats parsing utilities."""

from podman_tui.widgets.stats_bar import _format_bytes, _parse_stats


class TestFormatBytes:
    def test_bytes(self):
        assert _format_bytes(500) == "500B"

    def test_kilobytes(self):
        assert _format_bytes(2048) == "2.0KB"

    def test_megabytes(self):
        assert _format_bytes(5 * 1024 * 1024) == "5.0MB"

    def test_gigabytes(self):
        assert _format_bytes(2 * 1024 * 1024 * 1024) == "2.00GB"


class TestParseStats:
    def test_podman_style(self):
        data = {
            "CPU": 25.5,
            "MemUsage": 104857600,  # 100MB
            "MemLimit": 1073741824,  # 1GB
            "MemPerc": 9.8,
            "NetInput": 1024,
            "NetOutput": 2048,
            "BlockInput": 0,
            "BlockOutput": 4096,
            "PIDs": 12,
        }
        stats = _parse_stats(data)
        assert stats["cpu"] == "25.5%"
        assert "100.0MB" in stats["memory"]
        assert "1.00GB" in stats["memory"]
        assert stats["memory_pct"] == "9.8%"
        assert stats["pids"] == "12"

    def test_missing_fields(self):
        stats = _parse_stats({})
        assert stats["cpu"] == "N/A"
        assert stats["net_io"] == "0B / 0B"
        assert stats["pids"] == "N/A"

    def test_string_cpu(self):
        stats = _parse_stats({"CPU": "15.2%"})
        assert stats["cpu"] == "15.2%"
