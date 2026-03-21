"""Tests for backend data models."""


from podman_tui.backend.models import (
    Container,
    ContainerState,
    Image,
    Network,
    Pod,
    PortMapping,
    Subnet,
    Volume,
)


class TestContainer:
    def test_short_id(self):
        c = Container(id="abc123def456789", name="test", image="alpine")
        assert c.short_id == "abc123def456"

    def test_is_running(self):
        c = Container(id="abc", name="test", image="alpine", state=ContainerState.RUNNING)
        assert c.is_running is True

        c2 = Container(id="abc", name="test", image="alpine", state=ContainerState.EXITED)
        assert c2.is_running is False

    def test_ports_display(self):
        c = Container(
            id="abc",
            name="test",
            image="alpine",
            ports=[
                PortMapping(host_port=8080, container_port=80),
                PortMapping(host_port=443, container_port=443, protocol="tcp"),
            ],
        )
        assert "8080->80/tcp" in c.ports_display
        assert "443->443/tcp" in c.ports_display

    def test_defaults(self):
        c = Container(id="abc", name="test", image="alpine")
        assert c.state == ContainerState.UNKNOWN
        assert c.labels == {}
        assert c.ports == []
        assert c.mounts == []


class TestImage:
    def test_repository_and_tag(self):
        img = Image(id="abc", repo_tags=["docker.io/library/alpine:3.19"])
        assert img.repository == "docker.io/library/alpine"
        assert img.tag == "3.19"

    def test_no_tags(self):
        img = Image(id="abc")
        assert img.repository == "<none>"
        assert img.tag == "<none>"

    def test_size_human(self):
        assert Image(id="a", size=500).size_human == "500B"
        assert Image(id="a", size=2048).size_human == "2.0KB"
        assert Image(id="a", size=5 * 1024 * 1024).size_human == "5.0MB"
        assert Image(id="a", size=2 * 1024 * 1024 * 1024).size_human == "2.00GB"


class TestNetwork:
    def test_subnet_display(self):
        n = Network(
            id="abc",
            name="test",
            subnets=[Subnet(subnet="10.0.0.0/24", gateway="10.0.0.1")],
        )
        assert n.subnet_display == "10.0.0.0/24"
        assert n.gateway_display == "10.0.0.1"


class TestPod:
    def test_num_containers(self):
        p = Pod(
            id="abc",
            name="test",
            containers=[],
        )
        assert p.num_containers == 0


class TestVolume:
    def test_defaults(self):
        v = Volume(name="test-vol")
        assert v.driver == "local"
        assert v.scope == "local"
