# Agent guide

This file is the entry point for coding agents. It is kept short on purpose:
read it fully, then open only the documents your task needs.

stackwarden is a Python 3.11+ CLI, shipped as a container image, that lets a
language model manage Docker containers and homelab hosts through a small set
of risk-tiered tools. It must stay usable with small local models on weak
hardware.

## Commands

| Command | Use |
| --- | --- |
| `make install` | first-time setup inside an activated virtualenv |
| `make check` | lint, strict types, unit tests with coverage; must pass before you finish |
| `make format` | apply formatting and safe lint fixes |
| `make test` | unit tests only; under one second |
| `make test-integration` | tests that need a real Docker daemon |
| `make image` | build the container image |
| `pytest tests/unit/test_agent.py -k denied` | run one test while iterating |

## Layout

| Path | Holds |
| --- | --- |
| `src/stackwarden/cli.py` | argument parsing and wiring; no logic |
| `src/stackwarden/agent.py` | the request loop: model reply, tool calls, results |
| `src/stackwarden/safety.py` | risk tiers and the approval policy |
| `src/stackwarden/config.py` | settings from TOML and environment |
| `src/stackwarden/docker_cli.py` | the only place that starts a process |
| `src/stackwarden/llm/` | model protocol and the OpenAI-compatible client |
| `src/stackwarden/tools/` | tool registry and tool definitions |
| `scripts/check_commit_msg.py` | commit message check used by hooks and CI |
| `tests/unit/` | fast tests; fakes live in `tests/fakes.py` |
| `tests/integration/` | tests marked `integration` |
| `docs/` | topic documents, listed below |
| `docs/assets/` | README graphics as hand-edited SVG; update `roadmap.svg` when a phase changes state |

## Rules

1. Do not commit, push or open a pull request unless the person you work for
   asks you to.
2. Keep the change minimal. Do not add features, refactor nearby code or add
   dependencies that the task did not ask for. The only runtime dependency is
   `httpx`; ask before adding another.
3. No comments and no docstrings. Use a clearer name or a smaller function. If
   you believe a comment is required, ask first.
4. Plain ASCII only, in code, docs and commit messages. No emojis.
5. Functions stay small: complexity limit 8, enforced by the linter.
6. Every change in behavior comes with a unit test. Coverage must stay at or
   above the gate in `pyproject.toml`.
7. Unit tests never start a process, touch the Docker daemon or open a network
   connection. Use `FakeRunner`, `ScriptedModel` and `httpx.MockTransport`.
8. Every tool declares a `Risk`. Anything that changes state is `WRITE` or
   `DESTRUCTIVE`. Never lower a tier to make something convenient.
9. Never build a shell string. Processes get an argument list and every value
   that came from the model is validated first.
10. Tool output is text for a small model: compact, no JSON dumps, no noise.
11. No AI attribution, anywhere, ever: not in commit messages or trailers, not
    in pull requests, not in code, comments or docs. Turn off any automatic
    attribution your tool adds.

## Workflow

1. Read the document for your task from the table below.
2. Write or change the test first when fixing a bug.
3. Make the change.
4. Run `make check` and fix everything it reports.
5. Update `CHANGELOG.md` under `Unreleased` for user-visible changes, and the
   docs that describe what you changed.
6. Report what you changed, what you verified and what you could not verify.

## Commits

Only when asked. Use Conventional Commits: `type(scope): summary`, at most 72
characters, no trailing period, blank line before the body. No trailer or line
that credits a tool; the hook and CI reject them. Details are in
`CONTRIBUTING.md`.

## Documents

| Document | Open it when |
| --- | --- |
| `docs/architecture.md` | you need the data flow or are adding a module |
| `docs/adding-a-tool.md` | you are adding or changing a tool |
| `docs/small-models.md` | you are writing a tool, prompt, schema or recipe |
| `docs/safety.md` | your change can modify a host or handles model input |
| `docs/testing.md` | you are unsure how to test something |
| `docs/container.md` | you are changing the image or compose file |
| `docs/vision.md` | you are planning new work or need the roadmap |
| `CONTRIBUTING.md` | you are preparing a commit or pull request |

## Keeping this file useful

This file is loaded into every agent session, so each line costs context.
Add a rule here only if agents repeatedly get something wrong without it.
Anything longer than a few lines belongs in `docs/` with a row in the table.
