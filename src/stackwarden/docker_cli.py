from __future__ import annotations

import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from stackwarden.errors import ToolError

COMMAND_TIMEOUT_SECONDS = 60.0


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str


Runner = Callable[[Sequence[str]], CommandResult]


def run_subprocess(argv: Sequence[str]) -> CommandResult:
    try:
        completed = subprocess.run(
            list(argv),
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ToolError(f"executable not found: {argv[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"command timed out after {COMMAND_TIMEOUT_SECONDS:.0f}s") from exc
    return CommandResult(completed.returncode, completed.stdout, completed.stderr)


class DockerCli:
    def __init__(self, runner: Runner = run_subprocess, binary: str = "docker") -> None:
        self._runner = runner
        self._binary = binary

    def run(self, *args: str) -> CommandResult:
        result = self._runner([self._binary, *args])
        if result.returncode != 0:
            detail = result.stderr.strip() or f"exit code {result.returncode}"
            raise ToolError(f"docker {args[0]} failed: {detail}")
        return result
