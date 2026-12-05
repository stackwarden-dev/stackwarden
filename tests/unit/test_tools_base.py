from __future__ import annotations

from typing import Any

import pytest

from stackwarden.errors import ToolError
from stackwarden.llm.base import ToolSpec
from stackwarden.safety import Risk
from stackwarden.tools.base import Tool, ToolRegistry, clip_output


def make_tool(name: str = "echo") -> Tool:
    def handler(arguments: dict[str, Any]) -> str:
        return str(arguments)

    return Tool(
        name=name,
        description="Echo the arguments.",
        parameters={"type": "object", "properties": {}},
        risk=Risk.READ,
        handler=handler,
    )


def test_registry_returns_registered_tools() -> None:
    tool = make_tool()
    registry = ToolRegistry([tool])

    assert registry.get("echo") is tool
    assert list(registry) == [tool]


def test_registry_rejects_duplicate_names() -> None:
    registry = ToolRegistry([make_tool()])

    with pytest.raises(ValueError, match="tool already registered: echo"):
        registry.register(make_tool())


def test_registry_reports_unknown_tools() -> None:
    with pytest.raises(ToolError, match="unknown tool: missing"):
        ToolRegistry().get("missing")


def test_specs_expose_only_what_the_model_needs() -> None:
    registry = ToolRegistry([make_tool("a"), make_tool("b")])

    assert registry.specs() == [
        ToolSpec("a", "Echo the arguments.", {"type": "object", "properties": {}}),
        ToolSpec("b", "Echo the arguments.", {"type": "object", "properties": {}}),
    ]


def test_clip_output_keeps_short_text() -> None:
    assert clip_output("short", 10) == "short"
    assert clip_output("x" * 10, 10) == "x" * 10


def test_clip_output_keeps_head_and_tail_of_long_text() -> None:
    text = "H" * 50 + "M" * 900 + "T" * 50

    clipped = clip_output(text, 100)

    assert clipped.startswith("H" * 25)
    assert clipped.endswith("T" * 50)
    assert "[... 900 characters omitted ...]" in clipped
