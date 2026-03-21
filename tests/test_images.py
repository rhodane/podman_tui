"""Tests for image-related features: layer viewer and form validation."""

from podman_tui.widgets.layer_viewer import _format_layer_size, _truncate, format_layer_history


class TestFormatLayerSize:
    def test_bytes(self):
        assert _format_layer_size(500) == "500B"

    def test_kilobytes(self):
        assert _format_layer_size(2048) == "2.0KB"

    def test_megabytes(self):
        assert _format_layer_size(5 * 1024 * 1024) == "5.0MB"

    def test_gigabytes(self):
        assert _format_layer_size(2 * 1024 * 1024 * 1024) == "2.00GB"


class TestTruncate:
    def test_short(self):
        assert _truncate("hello", 10) == "hello"

    def test_exact(self):
        assert _truncate("hello", 5) == "hello"

    def test_long(self):
        result = _truncate("a" * 100, 20)
        assert len(result) == 20
        assert result.endswith("...")


class TestFormatLayerHistory:
    def test_empty(self):
        result = format_layer_history([])
        assert "No layer history" in result

    def test_single_layer(self):
        history = [
            {
                "Id": "abc123def456789",
                "Size": 5 * 1024 * 1024,
                "CreatedBy": "/bin/sh -c #(nop) CMD [\"/bin/bash\"]",
            }
        ]
        result = format_layer_history(history)
        assert "abc123def456" in result
        assert "5.0MB" in result
        assert "CMD" in result
        assert "1 layers" in result

    def test_run_cleanup(self):
        history = [
            {
                "Id": "abc123",
                "Size": 1024,
                "CreatedBy": "/bin/sh -c apt-get install -y curl",
            }
        ]
        result = format_layer_history(history)
        assert "RUN apt-get install -y curl" in result

    def test_multiple_layers(self):
        history = [
            {"Id": "aaa", "Size": 100, "CreatedBy": "CMD"},
            {"Id": "bbb", "Size": 200, "CreatedBy": "COPY"},
            {"Id": "ccc", "Size": 300, "CreatedBy": "RUN make"},
        ]
        result = format_layer_history(history)
        assert "3 layers" in result
        assert "600B" in result  # total size

    def test_missing_id(self):
        history = [{"Size": 0, "CreatedBy": "FROM scratch"}]
        result = format_layer_history(history)
        assert "<missing>" in result

    def test_with_tags(self):
        history = [
            {
                "Id": "abc123",
                "Size": 1024,
                "CreatedBy": "test",
                "Tags": ["myapp:latest"],
            }
        ]
        result = format_layer_history(history)
        assert "myapp:latest" in result
