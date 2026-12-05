from __future__ import annotations

import pytest

from stackwarden.docker_cli import DockerCli
from stackwarden.errors import ToolError
from stackwarden.tools import default_registry

pytestmark = pytest.mark.integration

MISSING_CONTAINER = "stackwarden-integration-no-such-container"


def test_list_containers_talks_to_the_daemon() -> None:
    registry = default_registry(DockerCli())

    output = registry.get("list_containers").handler({})

    assert output


def test_status_of_a_missing_container_is_a_tool_error() -> None:
    registry = default_registry(DockerCli())

    with pytest.raises(ToolError, match="docker inspect failed"):
        registry.get("container_status").handler({"container": MISSING_CONTAINER})
