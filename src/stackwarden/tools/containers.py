from __future__ import annotations

import re
from typing import Any

from stackwarden.docker_cli import DockerCli
from stackwarden.errors import ToolError
from stackwarden.safety import Risk
from stackwarden.tools.base import Tool

CONTAINER_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
DEFAULT_LOG_LINES = 50
MAX_LOG_LINES = 500

LIST_FORMAT = "{{.Names}}\t{{.Image}}\t{{.Status}}"
STATUS_FORMAT = (
    "name={{.Name}} image={{.Config.Image}} status={{.State.Status}} "
    "exit_code={{.State.ExitCode}} restarts={{.RestartCount}} "
    "started={{.State.StartedAt}} error={{.State.Error}}"
)

_NO_PARAMETERS: dict[str, Any] = {"type": "object", "properties": {}}
_CONTAINER_PROPERTY = {"type": "string", "description": "Container name or ID."}
_CONTAINER_PARAMETERS: dict[str, Any] = {
    "type": "object",
    "properties": {"container": _CONTAINER_PROPERTY},
    "required": ["container"],
}
_LOG_PARAMETERS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "container": _CONTAINER_PROPERTY,
        "lines": {
            "type": "integer",
            "description": f"Lines from the end of the log, 1 to {MAX_LOG_LINES}.",
        },
    },
    "required": ["container"],
}


def container_tools(docker: DockerCli) -> list[Tool]:
    return [
        _list_containers(docker),
        _container_status(docker),
        _container_logs(docker),
        _restart_container(docker),
    ]


def container_name(arguments: dict[str, Any]) -> str:
    name = arguments.get("container")
    if not isinstance(name, str) or not CONTAINER_NAME.fullmatch(name):
        raise ToolError("`container` must be a valid container name or ID")
    return name


def log_lines(arguments: dict[str, Any]) -> int:
    lines = arguments.get("lines", DEFAULT_LOG_LINES)
    if isinstance(lines, bool) or not isinstance(lines, int):
        raise ToolError("`lines` must be an integer")
    return max(1, min(lines, MAX_LOG_LINES))


def _list_containers(docker: DockerCli) -> Tool:
    def handler(_arguments: dict[str, Any]) -> str:
        output = docker.run("ps", "--all", "--format", LIST_FORMAT).stdout
        return output or "no containers"

    return Tool(
        name="list_containers",
        description="List every container with its image and status.",
        parameters=_NO_PARAMETERS,
        risk=Risk.READ,
        handler=handler,
    )


def _container_status(docker: DockerCli) -> Tool:
    def handler(arguments: dict[str, Any]) -> str:
        name = container_name(arguments)
        return docker.run("inspect", "--format", STATUS_FORMAT, name).stdout

    return Tool(
        name="container_status",
        description="Show state, exit code, restart count and start time for one container.",
        parameters=_CONTAINER_PARAMETERS,
        risk=Risk.READ,
        handler=handler,
    )


def _container_logs(docker: DockerCli) -> Tool:
    def handler(arguments: dict[str, Any]) -> str:
        name = container_name(arguments)
        result = docker.run("logs", "--tail", str(log_lines(arguments)), name)
        return (result.stdout + result.stderr) or "no log output"

    return Tool(
        name="container_logs",
        description="Read the most recent log lines of one container.",
        parameters=_LOG_PARAMETERS,
        risk=Risk.READ,
        handler=handler,
    )


def _restart_container(docker: DockerCli) -> Tool:
    def handler(arguments: dict[str, Any]) -> str:
        name = container_name(arguments)
        docker.run("restart", name)
        return f"restarted {name}"

    return Tool(
        name="restart_container",
        description="Restart one container.",
        parameters=_CONTAINER_PARAMETERS,
        risk=Risk.WRITE,
        handler=handler,
    )
