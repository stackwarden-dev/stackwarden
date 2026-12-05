# stackwarden

Manage Docker containers and homelab infrastructure by asking in plain language.
stackwarden connects a language model, running locally or hosted, to a small set
of audited tools and lets it inspect, diagnose and fix your stack under an
approval policy you control.

An example session:

```console
$ stackwarden ask "jellyfin is not responding, find out why and restart it if needed"
Allow restart_container {"container": "jellyfin"}? [y/N] y
jellyfin was in a restart loop after a failed plugin load. I restarted it and it
has been running for 20 seconds with no new errors in the log.
```

## Status

Pre-alpha. The foundation works end to end and is fully tested; most of the
product is still ahead. See [docs/vision.md](docs/vision.md) for the roadmap.

| Area | State |
| --- | --- |
| Agent loop with tool calling | working |
| Any OpenAI-compatible endpoint (Ollama, LM Studio, llama.cpp, vLLM, hosted APIs) | working |
| Risk tiers and operator approval | working |
| Container tools: list, status, logs, restart | working |
| Container image | working |
| Compose stacks, image updates, backups, plugin updates | planned |
| Two-tier memory with embeddings | planned |
| Remote hosts and whole-host Linux management | planned |
| Long-running service with an API | planned |

## Design goals

- **Works with small models on weak hardware.** Few tools, flat schemas, clipped
  output and deterministic recipes carry the load so a small local model only
  has to make simple choices. See [docs/small-models.md](docs/small-models.md).
- **Headroom.** Every token sent to the model is budgeted. Tool output is
  compact by default and clipped when long.
- **Safe by default.** Reads run freely, writes need approval, destructive
  actions always ask. See [docs/safety.md](docs/safety.md).
- **Local first.** Nothing leaves your network unless you point it at a hosted
  endpoint.

## Quick start

### Container

```console
$ git clone https://github.com/stackwarden-dev/stackwarden.git
$ cd stackwarden
$ cp .env.example .env
$ docker compose build
$ docker compose run --rm stackwarden ask "which containers are unhealthy?"
```

The compose file mounts the Docker socket and reaches a model server on the
host through `host.docker.internal`. Every setting in `.env` is explained in
[docs/container.md](docs/container.md).

### From source

Requires Python 3.11 or newer and the `docker` CLI.

```console
$ python -m venv .venv && . .venv/bin/activate
$ make install
$ export STACKWARDEN_MODEL=qwen3:8b
$ stackwarden tools
$ stackwarden ask "show me the last errors from jellyfin"
```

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

The model must support tool calling.

## Approval

| Risk | Examples | Default | With `--yes` |
| --- | --- | --- | --- |
| read | list, status, logs | runs | runs |
| write | restart | asks | runs |
| destructive | remove, prune | asks | asks |

When there is no terminal to ask on, anything that would ask is refused.

## Documentation

| Document | Read it when |
| --- | --- |
| [AGENTS.md](AGENTS.md) | you are a coding agent working in this repository |
| [CONTRIBUTING.md](CONTRIBUTING.md) | you want to send a change |
| [docs/vision.md](docs/vision.md) | you want to know where the project is going |
| [docs/architecture.md](docs/architecture.md) | you need to know how the pieces fit |
| [docs/small-models.md](docs/small-models.md) | you are designing a tool, prompt or recipe |
| [docs/safety.md](docs/safety.md) | your change can modify a host |
| [docs/adding-a-tool.md](docs/adding-a-tool.md) | you are adding a tool |
| [docs/testing.md](docs/testing.md) | you are writing or running tests |
| [docs/container.md](docs/container.md) | you are running or changing the image |

## License

[MIT](LICENSE)
