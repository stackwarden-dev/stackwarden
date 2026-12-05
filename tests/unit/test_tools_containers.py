from __future__ import annotations

from typing import Any

import pytest

from stackwarden.docker_cli import DockerCli
from stackwarden.errors import ToolError
from stackwarden.safety import Risk
from stackwarden.tools import default_registry
from stackwarden.tools.containers import (
    LIST_FORMAT,
    MAX_LOG_LINES,
    STATUS_FORMAT,
    container_name,
    log_lines,
)
from tests.fakes import FakeRunner, failed, ok


def call(runner: FakeRunner, tool: str, arguments: dict[str, Any] | None = None) -> str:
    registry = default_registry(DockerCli(runner))
    return registry.get(tool).handler(arguments or {})


def test_registry_exposes_the_expected_tools_and_risks() -> None:
    registry = default_registry(DockerCli(FakeRunner()))

    assert {tool.name: tool.risk for tool in registry} == {
        "list_containers": Risk.READ,
        "container_status": Risk.READ,
        "container_logs": Risk.READ,
        "restart_container": Risk.WRITE,
    }


def test_every_tool_declares_an_object_schema() -> None:
    for tool in default_registry(DockerCli(FakeRunner())):
        assert tool.parameters["type"] == "object"
        assert tool.description.endswith(".")


def test_list_containers() -> None:
    runner = FakeRunner([ok("jellyfin\tjellyfin/jellyfin\tUp 2 days\n")])

    output = call(runner, "list_containers")

    assert output == "jellyfin\tjellyfin/jellyfin\tUp 2 days\n"
    assert runner.calls == [["docker", "ps", "--all", "--format", LIST_FORMAT]]


def test_list_containers_when_there_are_none() -> None:
    assert call(FakeRunner([ok("")]), "list_containers") == "no containers"


def test_container_status() -> None:
    runner = FakeRunner([ok("name=/jellyfin status=running\n")])

    output = call(runner, "container_status", {"container": "jellyfin"})

    assert output == "name=/jellyfin status=running\n"
    assert runner.calls == [["docker", "inspect", "--format", STATUS_FORMAT, "jellyfin"]]


def test_container_logs_joins_both_streams() -> None:
    runner = FakeRunner([ok("started\n", "warning: slow disk\n")])

    output = call(runner, "container_logs", {"container": "jellyfin", "lines": 20})

    assert output == "started\nwarning: slow disk\n"
    assert runner.calls == [["docker", "logs", "--tail", "20", "jellyfin"]]


def test_container_logs_defaults_and_empty_output() -> None:
    runner = FakeRunner([ok("")])

    output = call(runner, "container_logs", {"container": "jellyfin"})

    assert output == "no log output"
    assert runner.calls == [["docker", "logs", "--tail", "50", "jellyfin"]]


def test_restart_container() -> None:
    runner = FakeRunner([ok("jellyfin\n")])

    output = call(runner, "restart_container", {"container": "jellyfin"})

    assert output == "restarted jellyfin"
    assert runner.calls == [["docker", "restart", "jellyfin"]]


def test_docker_failures_surface_as_tool_errors() -> None:
    runner = FakeRunner([failed("No such container: ghost")])

    with pytest.raises(ToolError, match="No such container: ghost"):
        call(runner, "restart_container", {"container": "ghost"})


@pytest.mark.parametrize("name", ["jellyfin", "my_app-1", "a1b2c3d4e5f6", "web.internal"])
def test_container_name_accepts_valid_names(name: str) -> None:
    assert container_name({"container": name}) == name


@pytest.mark.parametrize(
    "value",
    ["", "--privileged", "-f", "web; rm -rf /", "a b", "$(reboot)", "../etc", 7, None],
)
def test_container_name_rejects_unsafe_values(value: object) -> None:
    with pytest.raises(ToolError, match="valid container name"):
        container_name({"container": value})


def test_container_name_is_required() -> None:
    with pytest.raises(ToolError, match="valid container name"):
        container_name({})


def test_invalid_names_never_reach_docker() -> None:
    runner = FakeRunner()

    with pytest.raises(ToolError):
        call(runner, "restart_container", {"container": "--all"})

    assert runner.calls == []


@pytest.mark.parametrize(
    ("requested", "expected"),
    [(1, 1), (120, 120), (0, 1), (-5, 1), (10_000, MAX_LOG_LINES)],
)
def test_log_lines_are_clamped(requested: int, expected: int) -> None:
    assert log_lines({"lines": requested}) == expected


@pytest.mark.parametrize("value", ["20", 2.5, True, None])
def test_log_lines_must_be_an_integer(value: object) -> None:
    with pytest.raises(ToolError, match="`lines` must be an integer"):
        log_lines({"lines": value})
