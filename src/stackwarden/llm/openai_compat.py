from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

import httpx

from stackwarden.errors import ModelError
from stackwarden.llm.base import Message, ToolCall, ToolSpec


def build_client(
    base_url: str,
    api_key: str | None,
    timeout: float,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Client:
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    return httpx.Client(base_url=base_url, headers=headers, timeout=timeout, transport=transport)


class OpenAICompatModel:
    def __init__(self, client: httpx.Client, model: str) -> None:
        self._client = client
        self._model = model

    def complete(self, messages: Sequence[Message], tools: Sequence[ToolSpec]) -> Message:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [encode_message(message) for message in messages],
        }
        if tools:
            payload["tools"] = [encode_tool(tool) for tool in tools]
        return decode_reply(self._post(payload))

    def _post(self, payload: dict[str, Any]) -> Any:
        try:
            response = self._client.post("chat/completions", json=payload)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            raise ModelError(f"request to the model endpoint failed: {exc}") from exc
        except ValueError as exc:
            raise ModelError("the model endpoint returned a body that is not JSON") from exc


def encode_tool(tool: ToolSpec) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
        },
    }


def encode_message(message: Message) -> dict[str, Any]:
    if message.role == "tool":
        return {
            "role": "tool",
            "tool_call_id": message.tool_call_id,
            "content": message.content,
        }
    encoded: dict[str, Any] = {"role": message.role, "content": message.content}
    if message.tool_calls:
        encoded["tool_calls"] = [_encode_tool_call(call) for call in message.tool_calls]
    return encoded


def _encode_tool_call(call: ToolCall) -> dict[str, Any]:
    return {
        "id": call.id,
        "type": "function",
        "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
    }


def decode_reply(body: Any) -> Message:
    try:
        raw = body["choices"][0]["message"]
        calls = tuple(_decode_tool_call(call) for call in raw.get("tool_calls") or ())
        return Message(role="assistant", content=raw.get("content") or "", tool_calls=calls)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as exc:
        raise ModelError(f"unexpected reply from the model endpoint: {exc!r}") from exc


def _decode_tool_call(raw: Any) -> ToolCall:
    function = raw["function"]
    return ToolCall(
        id=str(raw["id"]),
        name=str(function["name"]),
        arguments=_decode_arguments(function.get("arguments")),
    )


def _decode_arguments(raw: Any) -> dict[str, Any]:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return {}
    parsed = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(parsed, dict):
        raise ValueError("tool call arguments must be a JSON object")
    return parsed
