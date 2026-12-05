from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from stackwarden.errors import ModelError
from stackwarden.llm.base import Message, ToolCall, ToolSpec
from stackwarden.llm.openai_compat import (
    OpenAICompatModel,
    build_client,
    decode_reply,
    encode_message,
    encode_tool,
)

Handler = Callable[[httpx.Request], httpx.Response]
SPEC = ToolSpec("restart_container", "Restart one container.", {"type": "object"})


def make_model(handler: Handler, api_key: str | None = "key") -> OpenAICompatModel:
    transport = httpx.MockTransport(handler)
    client = build_client("http://model.test/v1", api_key, 5.0, transport)
    return OpenAICompatModel(client, "test-model")


def reply_with(message: dict[str, Any]) -> Handler:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": message}]})

    return handler


def test_request_targets_the_chat_completions_endpoint() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "done"}}]})

    make_model(handler).complete([Message("user", "hello")], [SPEC])

    request = seen[0]
    assert request.method == "POST"
    assert str(request.url) == "http://model.test/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer key"
    assert json.loads(request.content) == {
        "model": "test-model",
        "messages": [{"role": "user", "content": "hello"}],
        "tools": [encode_tool(SPEC)],
    }


def test_request_omits_auth_and_tools_when_not_needed() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "done"}}]})

    make_model(handler, api_key=None).complete([Message("user", "hello")], [])

    assert "Authorization" not in seen[0].headers
    assert "tools" not in json.loads(seen[0].content)


def test_text_reply_is_decoded() -> None:
    reply = make_model(reply_with({"role": "assistant", "content": "all good"})).complete([], [])

    assert reply == Message(role="assistant", content="all good")


def test_tool_calls_are_decoded() -> None:
    raw = {
        "content": None,
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "restart_container", "arguments": '{"container": "web"}'},
            }
        ],
    }

    reply = make_model(reply_with(raw)).complete([], [SPEC])

    assert reply.content == ""
    assert reply.tool_calls == (ToolCall("call_1", "restart_container", {"container": "web"}),)


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        ({"container": "web"}, {"container": "web"}),
        ("", {}),
        ("   ", {}),
        (None, {}),
        ("{}", {}),
    ],
)
def test_argument_encodings_seen_in_the_wild(arguments: object, expected: dict[str, Any]) -> None:
    body = {
        "choices": [
            {
                "message": {
                    "tool_calls": [{"id": 1, "function": {"name": "t", "arguments": arguments}}]
                }
            }
        ]
    }

    assert decode_reply(body).tool_calls == (ToolCall("1", "t", expected),)


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"choices": []},
        {"choices": [{}]},
        {"choices": [{"message": None}]},
        {"choices": [{"message": {"tool_calls": [{"id": "1"}]}}]},
        {"choices": [{"message": {"tool_calls": [{"id": "1", "function": {"arguments": "{}"}}]}}]},
        [],
        None,
    ],
)
def test_malformed_replies_are_rejected(body: object) -> None:
    with pytest.raises(ModelError, match="unexpected reply"):
        decode_reply(body)


@pytest.mark.parametrize("arguments", ["not json", "[1, 2]", '"text"', 5])
def test_malformed_arguments_are_rejected(arguments: object) -> None:
    body = {
        "choices": [
            {
                "message": {
                    "tool_calls": [{"id": "1", "function": {"name": "t", "arguments": arguments}}]
                }
            }
        ]
    }

    with pytest.raises(ModelError, match="unexpected reply"):
        decode_reply(body)


def test_http_errors_become_model_errors() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    with pytest.raises(ModelError, match="request to the model endpoint failed"):
        make_model(handler).complete([], [])


def test_connection_errors_become_model_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ModelError, match="refused"):
        make_model(handler).complete([], [])


def test_non_json_bodies_become_model_errors() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>gateway</html>")

    with pytest.raises(ModelError, match="not JSON"):
        make_model(handler).complete([], [])


def test_tool_results_are_encoded_with_their_call_id() -> None:
    message = Message(role="tool", content="restarted web", tool_call_id="call_1")

    assert encode_message(message) == {
        "role": "tool",
        "tool_call_id": "call_1",
        "content": "restarted web",
    }


def test_assistant_tool_calls_are_encoded_with_json_arguments() -> None:
    call = ToolCall("call_1", "restart_container", {"container": "web"})
    message = Message(role="assistant", tool_calls=(call,))

    assert encode_message(message) == {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "restart_container", "arguments": '{"container": "web"}'},
            }
        ],
    }
