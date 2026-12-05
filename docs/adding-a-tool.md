# Adding a tool

Read [small-models.md](small-models.md) and [safety.md](safety.md) first. They
decide the shape of the tool; this page is only the mechanics.

## Checklist

1. Pick the name (`verb_noun`), the risk tier and at most three flat
   parameters.
2. Write the tests in `tests/unit/test_tools_<group>.py`.
3. Write the tool in `src/stackwarden/tools/<group>.py`.
4. Add it to the list returned by that group's factory, for example
   `container_tools`.
5. Update the expected tool list in `tests/unit/test_tools_containers.py` and
   `tests/unit/test_cli.py`.
6. Add a line to `CHANGELOG.md` and to the tables in `README.md`.
7. Run `make check`.

## Shape of a tool

A tool is a factory function that takes its dependencies and returns a `Tool`.
The handler is a closure, so nothing is global and everything can be faked.

```python
def _stop_container(docker: DockerCli) -> Tool:
    def handler(arguments: dict[str, Any]) -> str:
        name = container_name(arguments)
        docker.run("stop", name)
        return f"stopped {name}"

    return Tool(
        name="stop_container",
        description="Stop one running container.",
        parameters=_CONTAINER_PARAMETERS,
        risk=Risk.WRITE,
        handler=handler,
    )
```

## What the handler must do

- Validate every argument and raise `ToolError` with a one-line message that
  names the parameter.
- Call the outside world only through an injected dependency such as
  `DockerCli`.
- Return a short, non-empty string. Select fields with a format string instead
  of returning raw JSON.
- Let `ToolError` propagate. The agent turns it into a message for the model.

## What the tests must cover

```python
def test_stop_container() -> None:
    runner = FakeRunner([ok("jellyfin\n")])

    output = call(runner, "stop_container", {"container": "jellyfin"})

    assert output == "stopped jellyfin"
    assert runner.calls == [["docker", "stop", "jellyfin"]]
```

- The exact argument list passed to the runner.
- The exact text returned, including the empty-result case.
- Every validation rule, with hostile values.
- That invalid input never reaches the runner.
- The failure path when the command exits non-zero.

## A new group of tools

Create `src/stackwarden/tools/<group>.py` with a factory that returns a list
of tools, then extend `default_registry` in `src/stackwarden/tools/__init__.py`.
Keep in mind the limit on tools sent per request described in
[small-models.md](small-models.md).
