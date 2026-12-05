from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from stackwarden.docker_cli import CommandResult
from stackwarden.llm.base import Message, ToolSpec


@dataclass
class FakeRunner:
    results: list[CommandResult] = field(default_factory=list)
    calls: list[list[str]] = field(default_factory=list)

    def __call__(self, argv: Sequence[str]) -> CommandResult:
        self.calls.append(list(argv))
        if self.results:
            return self.results.pop(0)
        return CommandResult(0, "", "")


@dataclass
class ScriptedModel:
    replies: list[Message]
    seen: list[list[Message]] = field(default_factory=list)
    seen_tools: list[list[ToolSpec]] = field(default_factory=list)

    def complete(self, messages: Sequence[Message], tools: Sequence[ToolSpec]) -> Message:
        self.seen.append(list(messages))
        self.seen_tools.append(list(tools))
        return self.replies.pop(0)


def ok(stdout: str = "", stderr: str = "") -> CommandResult:
    return CommandResult(0, stdout, stderr)


def failed(stderr: str = "", returncode: int = 1) -> CommandResult:
    return CommandResult(returncode, "", stderr)
