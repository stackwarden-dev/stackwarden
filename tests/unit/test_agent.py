from __future__ import annotations

from typing import Any

import pytest

from stackwarden.agent import DENIED, SYSTEM_PROMPT, Agent, describe_call
from stackwarden.errors import AgentError, ToolError
from stackwarden.llm.base import Message, ToolCall
from stackwarden.safety import ApprovalPolicy, Risk
from stackwarden.tools.base import Tool, ToolRegistry
from tests.fakes import ScriptedModel


class Recorder:
    def __init__(self, output: str = "ok", error: str | None = None) -> None:
        self.output = output
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def __call__(self, arguments: dict[str, Any]) -> str:
        self.calls.append(arguments)
        if self.error:
            raise ToolError(self.error)
        return self.output


def make_tool(name: str, risk: Risk, handler: Recorder) -> Tool:
    return Tool(
        name=name,
        description=f"Test tool {name}.",
        parameters={"type": "object", "properties": {}},
        risk=risk,
        handler=handler,
    )


def calling(name: str, call_id: str = "c1", **arguments: Any) -> Message:
    return Message(role="assistant", tool_calls=(ToolCall(call_id, name, arguments),))


def final(text: str) -> Message:
    return Message(role="assistant", content=text)


def test_plain_answer_is_returned_without_running_tools() -> None:
    reader = Recorder()
    registry = ToolRegistry([make_tool("read", Risk.READ, reader)])
    model = ScriptedModel([final("nothing to do")])

    answer = Agent(model, registry, ApprovalPolicy()).run("hello")

    assert answer == "nothing to do"
    assert reader.calls == []
    assert model.seen[0] == [Message("system", SYSTEM_PROMPT), Message("user", "hello")]
    assert model.seen_tools[0] == registry.specs()


def test_tool_result_is_fed_back_to_the_model() -> None:
    reader = Recorder(output="web\tUp 2 days")
    registry = ToolRegistry([make_tool("read", Risk.READ, reader)])
    model = ScriptedModel([calling("read", "c7", verbose=True), final("web is up")])

    answer = Agent(model, registry, ApprovalPolicy()).run("is web up?")

    assert answer == "web is up"
    assert reader.calls == [{"verbose": True}]
    assert model.seen[1][-1] == Message(role="tool", content="web\tUp 2 days", tool_call_id="c7")


def test_every_call_in_one_reply_is_answered_in_order() -> None:
    reader = Recorder(output="r")
    registry = ToolRegistry([make_tool("read", Risk.READ, reader)])
    reply = Message(
        role="assistant",
        tool_calls=(ToolCall("a", "read", {"n": 1}), ToolCall("b", "read", {"n": 2})),
    )
    model = ScriptedModel([reply, final("done")])

    Agent(model, registry, ApprovalPolicy()).run("go")

    assert [message.tool_call_id for message in model.seen[1][-2:]] == ["a", "b"]
    assert reader.calls == [{"n": 1}, {"n": 2}]


def test_unapproved_write_is_not_executed() -> None:
    writer = Recorder()
    registry = ToolRegistry([make_tool("write", Risk.WRITE, writer)])
    model = ScriptedModel([calling("write"), final("could not restart")])

    Agent(model, registry, ApprovalPolicy()).run("restart web")

    assert writer.calls == []
    assert model.seen[1][-1].content == DENIED


def test_approval_is_asked_with_a_readable_summary() -> None:
    asked: list[str] = []

    def confirm(summary: str) -> bool:
        asked.append(summary)
        return True

    writer = Recorder(output="restarted web")
    registry = ToolRegistry([make_tool("write", Risk.WRITE, writer)])
    model = ScriptedModel([calling("write", container="web"), final("done")])

    Agent(model, registry, ApprovalPolicy(confirm=confirm)).run("restart web")

    assert asked == ['write {"container": "web"}']
    assert writer.calls == [{"container": "web"}]


def test_unknown_tool_is_reported_to_the_model() -> None:
    model = ScriptedModel([calling("teleport"), final("sorry")])

    Agent(model, ToolRegistry(), ApprovalPolicy()).run("go")

    assert model.seen[1][-1].content == "error: unknown tool: teleport"


def test_tool_failure_is_reported_to_the_model() -> None:
    reader = Recorder(error="No such container: ghost")
    registry = ToolRegistry([make_tool("read", Risk.READ, reader)])
    model = ScriptedModel([calling("read"), final("no such container")])

    answer = Agent(model, registry, ApprovalPolicy()).run("check ghost")

    assert answer == "no such container"
    assert model.seen[1][-1].content == "error: No such container: ghost"


def test_long_tool_output_is_clipped() -> None:
    reader = Recorder(output="x" * 5000)
    registry = ToolRegistry([make_tool("read", Risk.READ, reader)])
    model = ScriptedModel([calling("read"), final("done")])

    Agent(model, registry, ApprovalPolicy(), max_output_chars=200).run("logs")

    content = model.seen[1][-1].content
    assert "[... 4800 characters omitted ...]" in content
    assert len(content) < 300


def test_step_limit_stops_a_model_that_never_finishes() -> None:
    reader = Recorder()
    registry = ToolRegistry([make_tool("read", Risk.READ, reader)])
    model = ScriptedModel([calling("read") for _ in range(3)])

    with pytest.raises(AgentError, match="no final answer after 3 steps"):
        Agent(model, registry, ApprovalPolicy(), max_steps=3).run("loop")

    assert len(reader.calls) == 3


def test_describe_call_is_stable() -> None:
    call = ToolCall("c1", "restart_container", {"b": 2, "a": 1})

    assert describe_call(call) == 'restart_container {"a": 1, "b": 2}'
