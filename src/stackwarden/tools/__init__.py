from stackwarden.docker_cli import DockerCli
from stackwarden.tools.base import Tool, ToolRegistry, clip_output
from stackwarden.tools.containers import container_tools


def default_registry(docker: DockerCli) -> ToolRegistry:
    return ToolRegistry(container_tools(docker))


__all__ = ["Tool", "ToolRegistry", "clip_output", "default_registry"]
