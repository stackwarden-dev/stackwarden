<p align="center">
  <img src="docs/assets/banner.svg" width="880" alt="stackwarden: run your containers and homelab by asking">
</p>

<p align="center">
  <a href="https://github.com/stackwarden-dev/stackwarden/actions/workflows/ci.yml"><img src="https://github.com/stackwarden-dev/stackwarden/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/status-pre--alpha-e3b341" alt="Status: pre-alpha">
  <img src="https://img.shields.io/badge/python-3.11%20to%203.14-3fd0b6" alt="Python 3.11 to 3.14">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8b98a9" alt="License: MIT"></a>
</p>

stackwarden lets you manage Docker containers, and in time your whole homelab,
by asking in plain language. It connects a language model that you choose,
running on your own hardware or hosted, to a small set of audited tools. The
model can look at anything, but it cannot change anything until you approve
the exact action.

It is built to work with small local models on modest hardware, not only with
large hosted ones.

<p align="center">
  <img src="docs/assets/demo.svg" width="880" alt="Terminal session: stackwarden lists its tools, then diagnoses and restarts a stopped container after asking for approval">
</p>

The session above is real. It was captured from stackwarden running against a
14B model served locally by Ollama.

## What it can do right now

stackwarden is pre-alpha. The foundation works end to end and is fully tested,
and it does a small number of things well:

- **Answer questions about your containers.** Which are running, which have
  stopped, what state and exit code each is in, how often one has restarted.
- **Read logs and explain them.** It pulls the recent log lines of a container
  and tells you what went wrong.
- **Restart a container.** Only after you approve the exact call, or
  automatically if you pass `--yes`.
- **Survive a confused model.** A wrong container name or a failed command is
  reported back to the model so it can correct itself, and a step limit stops
  it if it cannot.
- **Run anywhere Docker runs.** From source, or as a container image that
  talks to the host through the Docker socket.

What it cannot do yet: compose stacks, image updates, plugin updates, backups,
managing the Linux host itself, remembering your setup between runs, alerts,
scheduled jobs and a web interface. All of these are on the
[roadmap](#status-and-roadmap).

## How it works

<p align="center">
  <img src="docs/assets/how-it-works.svg" width="880" alt="How stackwarden works: your request goes to an agent loop that talks to a language model, passes every change through an approval gate, and runs validated tools against Docker">
</p>

Every tool declares how much damage it can do, and that decides whether you
are asked:

| Risk | Examples | Default | With `--yes` |
| --- | --- | --- | --- |
| read | list, status, logs | runs | runs |
| write | restart | asks | runs |
| destructive | remove, prune | asks | asks |

When there is no terminal to ask on, anything that would ask is refused. The
reasoning behind this is in [docs/safety.md](docs/safety.md).

## Quick start

### As a container

```console
$ git clone https://github.com/stackwarden-dev/stackwarden.git
$ cd stackwarden
$ cp .env.example .env
$ docker compose build
$ docker compose run --rm stackwarden ask "which containers are stopped, and why?"
```

The compose file mounts the Docker socket and reaches a model server on the
host through `host.docker.internal`. Every setting in `.env` is explained in
[docs/container.md](docs/container.md).

### From source

Requires Python 3.11 or newer and the `docker` CLI.

```console
$ python -m venv .venv && . .venv/bin/activate
$ make install
$ export STACKWARDEN_MODEL=qwen3:14b
$ stackwarden tools
$ stackwarden ask "show me the last errors from jellyfin"
```

## Models

stackwarden talks to any endpoint that implements the OpenAI chat completions
API with tool calling. You choose it with two settings: a base URL and a model
name.

| Endpoint | State |
| --- | --- |
| Ollama | tested |
| LM Studio, llama.cpp server, vLLM | same API, expected to work, not yet tested |
| Hosted APIs with an OpenAI-compatible endpoint | same API, expected to work, not yet tested |

The model must support tool calling. If you try an endpoint that is not marked
as tested, please open an issue with the result.

With a hosted endpoint, container names, status and log lines are sent to that
provider. With a local one, nothing leaves your network.

## Configuration

Settings come from a TOML file and from environment variables. Environment
variables win. The file is read from `~/.config/stackwarden/config.toml` or
from the path given with `--config`.

| Key | Environment variable | Default |
| --- | --- | --- |
| `model` | `STACKWARDEN_MODEL` | required |
| `base_url` | `STACKWARDEN_BASE_URL` | `http://localhost:11434/v1` |
| `api_key` | `STACKWARDEN_API_KEY` | none |
| `max_steps` | `STACKWARDEN_MAX_STEPS` | `12` |
| `max_output_chars` | `STACKWARDEN_MAX_OUTPUT_CHARS` | `4000` |
| `request_timeout` | `STACKWARDEN_REQUEST_TIMEOUT` | `120` |

## Design goals

- **Small models on weak hardware come first.** Few tools, flat schemas,
  clipped output and deterministic recipes carry the load, so a small local
  model only has to make simple choices. See
  [docs/small-models.md](docs/small-models.md).
- **Headroom.** Every token sent to the model is budgeted. Tool output is
  compact by default and clipped when long, so the model spends its context on
  your problem.
- **You stay in control.** Nothing changes without an approval policy that you
  set.
- **Local first.** A hosted model is an option, never a requirement.

## Status and roadmap

<p align="center">
  <img src="docs/assets/roadmap.svg" width="880" alt="Roadmap: phase 0 foundation is done, phase 1 container operations is next, phases 2 to 8 are planned">
</p>

| Capability | State |
| --- | --- |
| Agent loop with tool calling | working |
| OpenAI-compatible model endpoints | working |
| Risk tiers and operator approval | working |
| Container tools: list, status, logs, restart | working |
| Container image and compose file | working |
| Compose stacks, image updates, allowlisted exec | next |
| Recipes such as "update my Jellyfin plugins and restart" | planned |
| Backups with restore and verification | planned |
| Two-tier memory with local embeddings | planned |
| Linux hosts and remote machines over SSH | planned |
| Local web interface, backed by a database | planned |
| Alerts that ask you what to do, by email and other channels | planned |
| Automations: "when this happens, do that", and schedules | planned |
| Tools and memory for coding agents | planned |

Phases are ordered by dependency, not by date. The details and the open design
decisions are in [docs/vision.md](docs/vision.md).

## Documentation

| Document | Read it when |
| --- | --- |
| [docs/vision.md](docs/vision.md) | you want to know where the project is going |
| [docs/architecture.md](docs/architecture.md) | you need to know how the pieces fit |
| [docs/small-models.md](docs/small-models.md) | you are designing a tool, prompt or recipe |
| [docs/safety.md](docs/safety.md) | your change can modify a host |
| [docs/adding-a-tool.md](docs/adding-a-tool.md) | you are adding a tool |
| [docs/testing.md](docs/testing.md) | you are writing or running tests |
| [docs/container.md](docs/container.md) | you are running or changing the image |
| [AGENTS.md](AGENTS.md) | you are a coding agent working in this repository |

## Contributing

Contributions are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) has the full
protocol: setup, code standards, tests, commit format and review. `make check`
runs everything CI runs.

Security problems should be reported privately; see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
