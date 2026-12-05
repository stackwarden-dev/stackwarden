from __future__ import annotations

import subprocess
import sys

import pytest

from stackwarden.docker_cli import CommandResult, DockerCli, run_subprocess
from stackwarden.errors import ToolError
from tests.fakes import FakeRunner, failed, ok


def test_run_prefixes_the_binary_and_returns_the_result() -> None:
    runner = FakeRunner([ok("web\n")])

    result = DockerCli(runner).run("ps", "--all")

    assert runner.calls == [["docker", "ps", "--all"]]
    assert result == CommandResult(0, "web\n", "")


def test_run_uses_the_configured_binary() -> None:
    runner = FakeRunner()

    DockerCli(runner, binary="podman").run("ps")

    assert runner.calls == [["podman", "ps"]]


def test_failure_reports_stderr() -> None:
    runner = FakeRunner([failed("No such container: web\n")])

    with pytest.raises(ToolError, match="docker restart failed: No such container: web"):
        DockerCli(runner).run("restart", "web")


def test_failure_without_stderr_reports_the_exit_code() -> None:
    runner = FakeRunner([failed("", returncode=125)])

    with pytest.raises(ToolError, match="exit code 125"):
        DockerCli(runner).run("ps")


def test_run_subprocess_captures_both_streams() -> None:
    script = "import sys; print('out'); print('err', file=sys.stderr); sys.exit(3)"

    result = run_subprocess([sys.executable, "-c", script])

    assert result == CommandResult(3, "out\n", "err\n")


def test_run_subprocess_reports_a_missing_executable() -> None:
    with pytest.raises(ToolError, match="executable not found: stackwarden-no-such-binary"):
        run_subprocess(["stackwarden-no-such-binary"])


def test_run_subprocess_reports_a_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    def raise_timeout(*_args: object, **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd="docker", timeout=60)

    monkeypatch.setattr(subprocess, "run", raise_timeout)

    with pytest.raises(ToolError, match="timed out after 60s"):
        run_subprocess(["docker", "ps"])
