"""Tests for form parsing utilities."""

from podman_tui.forms.parsing import (
    container_config_from_form,
    network_config_from_form,
    parse_command,
    parse_kv_pairs,
    parse_memory_string,
    parse_mounts,
    parse_ports,
    pod_config_from_form,
    volume_config_from_form,
)


class TestParseKvPairs:
    def test_empty(self):
        assert parse_kv_pairs("") == {}
        assert parse_kv_pairs("  ") == {}

    def test_single_pair(self):
        assert parse_kv_pairs("FOO=bar") == {"FOO": "bar"}

    def test_multiple_pairs(self):
        result = parse_kv_pairs("FOO=bar, DEBUG=1, NAME=hello world")
        assert result == {"FOO": "bar", "DEBUG": "1", "NAME": "hello world"}

    def test_ignores_no_equals(self):
        result = parse_kv_pairs("FOO=bar, invalid, BAZ=qux")
        assert result == {"FOO": "bar", "BAZ": "qux"}


class TestParsePorts:
    def test_empty(self):
        assert parse_ports("") == []
        assert parse_ports("  ") == []

    def test_single_port(self):
        result = parse_ports("8080:80")
        assert len(result) == 1
        assert result[0].host_port == 8080
        assert result[0].container_port == 80
        assert result[0].protocol == "tcp"

    def test_multiple_ports(self):
        result = parse_ports("8080:80, 443:443")
        assert len(result) == 2
        assert result[1].host_port == 443

    def test_with_protocol(self):
        result = parse_ports("5353:53/udp")
        assert len(result) == 1
        assert result[0].host_port == 5353
        assert result[0].container_port == 53
        assert result[0].protocol == "udp"

    def test_mixed_protocols(self):
        result = parse_ports("8080:80/tcp, 5353:53/udp")
        assert result[0].protocol == "tcp"
        assert result[1].protocol == "udp"


class TestParseCommand:
    def test_empty(self):
        assert parse_command("") == []
        assert parse_command("  ") == []

    def test_simple(self):
        assert parse_command("/bin/bash") == ["/bin/bash"]

    def test_with_args(self):
        assert parse_command("/bin/bash -c 'echo hello'") == [
            "/bin/bash",
            "-c",
            "echo hello",
        ]


class TestParseMounts:
    def test_empty(self):
        assert parse_mounts("") == []
        assert parse_mounts("  ") == []

    def test_bind_mount(self):
        result = parse_mounts("/host/path:/container/path")
        assert len(result) == 1
        assert result[0].type == "bind"
        assert result[0].source == "/host/path"
        assert result[0].destination == "/container/path"
        assert result[0].read_only is False

    def test_bind_mount_readonly(self):
        result = parse_mounts("/data:/data:ro")
        assert result[0].read_only is True

    def test_named_volume(self):
        result = parse_mounts("myvolume:/data")
        assert result[0].type == "volume"
        assert result[0].source == "myvolume"

    def test_multiple_mounts(self):
        result = parse_mounts("/src:/app, dbdata:/var/lib/db:ro")
        assert len(result) == 2
        assert result[0].type == "bind"
        assert result[1].type == "volume"
        assert result[1].read_only is True


class TestParseMemoryString:
    def test_none_for_empty(self):
        assert parse_memory_string("") is None
        assert parse_memory_string("  ") is None

    def test_bytes(self):
        assert parse_memory_string("1048576") == 1048576

    def test_kilobytes(self):
        assert parse_memory_string("512k") == 512 * 1024

    def test_megabytes(self):
        assert parse_memory_string("256m") == 256 * 1024 * 1024

    def test_gigabytes(self):
        assert parse_memory_string("2g") == 2 * 1024 * 1024 * 1024

    def test_float_value(self):
        assert parse_memory_string("1.5g") == int(1.5 * 1024 * 1024 * 1024)

    def test_invalid(self):
        assert parse_memory_string("abc") is None
        assert parse_memory_string("12x") is None


class TestContainerConfigFromForm:
    def test_minimal(self):
        config = container_config_from_form({"image": "nginx"})
        assert config.image == "nginx"
        assert config.name == ""
        assert config.command == []
        assert config.ports == []
        assert config.entrypoint is None
        assert config.cpu_limit is None
        assert config.memory_limit is None

    def test_full(self):
        config = container_config_from_form(
            {
                "image": "nginx:latest",
                "name": "web",
                "command": "/bin/bash -c 'echo hi'",
                "entrypoint": "/docker-entrypoint.sh",
                "ports": "8080:80, 443:443/tcp",
                "env": "FOO=bar, DEBUG=1",
                "labels": "app=web",
                "mounts": "/src:/app, data:/var/data:ro",
                "network": "my-network",
                "hostname": "webhost",
                "working_dir": "/app",
                "user": "1000:1000",
                "restart_policy": "always",
                "cpu_limit": "1.5",
                "memory_limit": "512m",
                "privileged": "True",
                "pod": "mypod",
            }
        )
        assert config.image == "nginx:latest"
        assert config.name == "web"
        assert config.command == ["/bin/bash", "-c", "echo hi"]
        assert config.entrypoint == ["/docker-entrypoint.sh"]
        assert len(config.ports) == 2
        assert config.env == {"FOO": "bar", "DEBUG": "1"}
        assert config.labels == {"app": "web"}
        assert len(config.mounts) == 2
        assert config.network == "my-network"
        assert config.hostname == "webhost"
        assert config.working_dir == "/app"
        assert config.user == "1000:1000"
        assert config.restart_policy == "always"
        assert config.cpu_limit == 1.5
        assert config.memory_limit == 512 * 1024 * 1024
        assert config.privileged is True
        assert config.pod == "mypod"


class TestVolumeConfigFromForm:
    def test_minimal(self):
        config = volume_config_from_form({})
        assert config.name == ""
        assert config.driver == "local"

    def test_with_options(self):
        config = volume_config_from_form(
            {
                "name": "mydata",
                "driver": "local",
                "labels": "env=prod",
                "options": "type=tmpfs",
            }
        )
        assert config.name == "mydata"
        assert config.labels == {"env": "prod"}
        assert config.options == {"type": "tmpfs"}


class TestNetworkConfigFromForm:
    def test_minimal(self):
        config = network_config_from_form({"name": "mynet"})
        assert config.name == "mynet"
        assert config.driver == "bridge"

    def test_full(self):
        config = network_config_from_form(
            {
                "name": "mynet",
                "driver": "macvlan",
                "subnet": "10.10.0.0/24",
                "gateway": "10.10.0.1",
                "labels": "env=prod",
                "internal": "True",
                "ipv6_enabled": "True",
            }
        )
        assert config.driver == "macvlan"
        assert config.subnet == "10.10.0.0/24"
        assert config.gateway == "10.10.0.1"
        assert config.internal is True
        assert config.ipv6_enabled is True


class TestPodConfigFromForm:
    def test_minimal(self):
        config = pod_config_from_form({"name": "mypod"})
        assert config.name == "mypod"
        assert config.ports == []
        assert config.dns == []

    def test_with_dns_and_ports(self):
        config = pod_config_from_form(
            {
                "name": "mypod",
                "ports": "8080:80",
                "dns": "8.8.8.8, 1.1.1.1",
                "hostname": "myhost",
            }
        )
        assert len(config.ports) == 1
        assert config.dns == ["8.8.8.8", "1.1.1.1"]
        assert config.hostname == "myhost"
