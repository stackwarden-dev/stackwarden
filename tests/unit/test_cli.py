from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

import httpx
import pytest

from stackwarden import __version__, cli
from stackwarden.docker_cli import DockerCli
from stackwarden.llm.openai_compat import build_client
from stackwarden.safety import Risk
from tests.fakes import FakeRunner, ok


@pytest.fixture
def config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in ("MODEL", "BASE_URL", "API_KEY", "MAX_STEPS", "MAX_OUTPUT_CHARS"):
        monkeypatch.delenv(f"STACKWARDEN_{name}", raising=False)
    monkeypatch.delenv("STACKWARDEN_REQUEST_TIMEOUT", raising=False)
    path = tmp_path / "config.toml"
    path.write_text('model = "test-model"\nbase_url = "http://model.test/v1"\n', encoding="utf-8")
    return path


def scripted_endpoint(replies: list[dict[str, object]]) -> httpx.MockTransport:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": replies.pop(0)}]})

    return httpx.MockTransport(handler)


def wire_fakes(
    monkeypatch: pytest.MonkeyPatch,
    replies: list[dict[str, object]],
    runner: FakeRunner,
) -> None:
    transport = scripted_endpoint(replies)

    def fake_client(base_url: str, api_key: str | None, timeout: float) -> httpx.Client:
        return build_client(base_url, api_key, timeout, transport)

    monkeypatch.setattr(cli, "build_client", fake_client)
    monkeypatch.setattr(cli, "DockerCli", lambda: DockerCli(runner))


def restart_call(container: str) -> dict[str, object]:
    arguments = json.dumps({"container": container})
    function = {"name": "restart_container", "arguments": arguments}
    return {"content": None, "tool_calls": [{"id": "c1", "function": function}]}


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])

    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"stackwarden {__version__}"


def test_a_command_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.main([])

    assert exit_info.value.code == 2
    assert "usage: stackwarden" in capsys.readouterr().err


def test_tools_lists_every_tool_with_its_risk(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["tools"]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[:2] for line in lines] == [
        ["list_containers", "read"],
        ["container_status", "read"],
        ["container_logs", "read"],
        ["restart_container", "write"],
    ]


def test_ask_runs_the_whole_chain(
    config_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner = FakeRunner([ok("jellyfin\n")])
    wire_fakes(monkeypatch, [restart_call("jellyfin"), {"content": "Restarted jellyfin."}], runner)

    code = cli.main(["ask", "restart jellyfin", "--yes", "--config", str(config_file)])

    assert code == 0
    assert runner.calls == [["docker", "restart", "jellyfin"]]
    assert capsys.readouterr().out.strip() == "Restarted jellyfin."


def test_ask_without_yes_does_not_write_when_not_interactive(
    config_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner = FakeRunner()
    wire_fakes(monkeypatch, [restart_call("jellyfin"), {"content": "Not approved."}], runner)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)

    code = cli.main(["ask", "restart jellyfin", "--config", str(config_file)])

    assert code == 0
    assert runner.calls == []
    assert capsys.readouterr().out.strip() == "Not approved."


@pytest.mark.usefixtures("config_file")
def test_errors_are_reported_on_stderr_with_exit_code_one(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = cli.main(["ask", "anything", "--config", str(tmp_path / "absent.toml")])

    assert code == 1
    assert capsys.readouterr().err.startswith("stackwarden: config file not found")


def test_module_entry_point(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "argv", ["stackwarden", "tools"])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("stackwarden", run_name="__main__")

    assert exit_info.value.code == 0
    assert "list_containers" in capsys.readouterr().out


def test_policy_auto_approves_writes_only_with_yes() -> None:
    assert cli.build_policy(auto_approve_writes=False).auto_approve is Risk.READ
    assert cli.build_policy(auto_approve_writes=True).auto_approve is Risk.WRITE
    assert cli.build_policy(auto_approve_writes=True).confirm is cli.prompt_operator


def test_prompt_refuses_when_stdin_is_not_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)

    assert cli.prompt_operator("restart web") is False


@pytest.mark.parametrize(
    ("answer", "expected"),
    [("y", True), ("YES", True), (" y ", True), ("n", False), ("", False), ("maybe", False)],
)
def test_prompt_accepts_only_an_explicit_yes(
    monkeypatch: pytest.MonkeyPatch,
    answer: str,
    expected: bool,
) -> None:
    prompts: list[str] = []

    def fake_input(prompt: str) -> str:
        prompts.append(prompt)
        return answer

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", fake_input)

    assert cli.prompt_operator("restart web") is expected
    assert prompts == ["Allow restart web? [y/N] "]
