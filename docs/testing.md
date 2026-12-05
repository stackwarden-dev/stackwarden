# Testing

## Commands

| Command | What it runs |
| --- | --- |
| `make check` | lint, format check, strict types, unit tests with coverage |
| `make test` | unit tests with the coverage gate |
| `make test-integration` | tests marked `integration`; needs a Docker daemon |
| `pytest tests/unit/test_agent.py` | one file |
| `pytest -k "clip"` | tests whose name matches |
| `pytest --cov --cov-report=html` | coverage report in `htmlcov/` |

CI runs all of this on every pull request, on each supported Python version,
and also builds the image.

## Layers

| Layer | Location | May touch | Speed |
| --- | --- | --- | --- |
| Unit | `tests/unit/` | memory and `tmp_path` only | whole suite under a second |
| Integration | `tests/integration/` | a real Docker daemon, read-only unless it cleans up | seconds |

Unit tests are the default and are what the coverage gate measures.
Integration tests are deselected unless you ask for them.

## Test doubles

All in `tests/fakes.py`.

| Double | Replaces | Use |
| --- | --- | --- |
| `FakeRunner` | process execution | queue `ok(...)` and `failed(...)` results, then assert on `runner.calls` |
| `ScriptedModel` | the model | give it the replies in order, then assert on `model.seen` |
| `httpx.MockTransport` | the network | pass to `build_client` to test the HTTP client |

Prefer these to `monkeypatch`. Reach for `monkeypatch` only at the outermost
edge, as `tests/unit/test_cli.py` does to wire fakes into `main`.

## Rules

1. A unit test never starts a process, opens a socket or reads outside
   `tmp_path`. If you need to, the code under test is missing a seam.
2. One behavior per test. The name states the behavior:
   `test_unapproved_write_is_not_executed`.
3. Arrange, act, assert, separated by blank lines. No logic in tests.
4. Assert on exact values: the full argument list, the full output string.
5. Use `pytest.mark.parametrize` for the same check over many inputs.
6. Test failure paths as carefully as success paths, especially validation.
7. A bug fix starts with a test that fails for the right reason.
8. Tests are typed and linted like the rest of the code.

## Coverage

The gate is in `pyproject.toml` under `[tool.coverage.report]` and counts
branches. Do not lower it and do not exclude code to satisfy it. If a line
cannot be covered, the design probably needs a seam.

## Integration tests

- Mark the module with `pytestmark = pytest.mark.integration`.
- Leave the host as you found it. Create only resources with a
  `stackwarden-integration-` prefix and remove them in a fixture finalizer.
- Never depend on containers that happen to exist on the machine.

## Trying it against a real model

Automated tests use scripted replies. Before proposing a new tool or prompt
change, run it by hand against the smallest model you can and note the model
in the pull request:

```console
$ export STACKWARDEN_MODEL=<model>
$ stackwarden ask "which containers are stopped?"
```
