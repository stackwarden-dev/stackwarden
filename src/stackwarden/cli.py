from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from stackwarden import __version__
from stackwarden.agent import Agent
from stackwarden.config import Config, load_config
from stackwarden.docker_cli import DockerCli
from stackwarden.errors import StackwardenError
from stackwarden.llm.openai_compat import OpenAICompatModel, build_client
from stackwarden.safety import ApprovalPolicy, Risk
from stackwarden.tools import default_registry


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result: int = args.handler(args)
    except StackwardenError as exc:
        print(f"stackwarden: {exc}", file=sys.stderr)
        return 1
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stackwarden",
        description="Manage Docker containers through a local or hosted language model.",
    )
    parser.add_argument("--version", action="version", version=f"stackwarden {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    ask = commands.add_parser("ask", help="carry out a request written in plain language")
    ask.add_argument("request", help="what you want done, in quotes")
    ask.add_argument("--config", type=Path, help="path to a TOML config file")
    ask.add_argument(
        "--yes",
        action="store_true",
        help="approve write actions without prompting; destructive actions still prompt",
    )
    ask.set_defaults(handler=run_ask)

    tools = commands.add_parser("tools", help="list the tools the model may call")
    tools.set_defaults(handler=run_tools)
    return parser


def run_ask(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    agent = build_agent(config, build_policy(auto_approve_writes=args.yes))
    print(agent.run(args.request))
    return 0


def run_tools(_args: argparse.Namespace) -> int:
    for tool in default_registry(DockerCli()):
        print(f"{tool.name:<20} {tool.risk.name.lower():<12} {tool.description}")
    return 0


def build_agent(config: Config, policy: ApprovalPolicy) -> Agent:
    client = build_client(config.base_url, config.api_key, config.request_timeout)
    return Agent(
        model=OpenAICompatModel(client, config.model),
        registry=default_registry(DockerCli()),
        policy=policy,
        max_steps=config.max_steps,
        max_output_chars=config.max_output_chars,
    )


def build_policy(auto_approve_writes: bool) -> ApprovalPolicy:
    level = Risk.WRITE if auto_approve_writes else Risk.READ
    return ApprovalPolicy(auto_approve=level, confirm=prompt_operator)


def prompt_operator(summary: str) -> bool:
    if not sys.stdin.isatty():
        return False
    answer = input(f"Allow {summary}? [y/N] ")
    return answer.strip().lower() in {"y", "yes"}
