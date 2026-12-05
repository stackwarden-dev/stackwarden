# Running as a container

## Build

```console
$ make image
```

or `docker compose build`. The image is based on `python:3.13-slim`, carries
the static `docker` client, and runs as an unprivileged user.

## Configure

Copy `.env.example` to `.env` and set:

| Variable | Meaning |
| --- | --- |
| `STACKWARDEN_MODEL` | model name as your endpoint knows it; must support tool calling |
| `STACKWARDEN_BASE_URL` | OpenAI-compatible endpoint, including the `/v1` path |
| `STACKWARDEN_API_KEY` | key for a hosted endpoint; leave empty for a local one |
| `DOCKER_GID` | group that owns the Docker socket on the host |

Find the group with:

```console
$ stat -c %g /var/run/docker.sock
```

`.env` is ignored by git. Never commit it.

## Run

```console
$ docker compose run --rm stackwarden tools
$ docker compose run --rm stackwarden ask "which containers are unhealthy?"
```

`compose run` attaches a terminal, so approval prompts work. Add `--yes`
after `ask` to approve write actions without a prompt.

Without compose:

```console
$ docker run --rm -it \
    --env-file .env \
    --add-host host.docker.internal:host-gateway \
    --group-add "$(stat -c %g /var/run/docker.sock)" \
    -v /var/run/docker.sock:/var/run/docker.sock \
    stackwarden:local ask "list my containers"
```

## Reaching the model server

- **Model server on the same host.** The compose file maps
  `host.docker.internal` to the host. The server must listen on an address
  the container can reach, not only on `127.0.0.1`. For Ollama that means
  starting it with `OLLAMA_HOST=0.0.0.0`.
- **Model server on another machine.** Put its address in
  `STACKWARDEN_BASE_URL`.
- **Hosted endpoint.** Set `STACKWARDEN_BASE_URL` and `STACKWARDEN_API_KEY`.
  Container names, logs and status will be sent to that provider.

## Notes

- The container counts itself: while a request runs, `list_containers` shows
  one more container than you would otherwise see.
- Mounting the Docker socket grants control of the host's Docker daemon. Read
  [safety.md](safety.md) before running this on a machine that matters.
- The image holds no state. Persistent memory is planned; see
  [vision.md](vision.md).
