# Architecture

## Flow of one request

```text
operator
   |  stackwarden ask "restart jellyfin"
   v
cli.py ---- load_config() ----> Config
   |
   v
Agent.run(request)
   |
   |   +--------------------------------------------+
   |   |  loop, at most max_steps times             |
   |   |                                            |
   |   |  ChatModel.complete(messages, tool specs)  |
   |   |        |                                   |
   |   |        +-- no tool calls: return the text  |
   |   |        |                                   |
   |   |        +-- tool calls, for each one:       |
   |   |              ToolRegistry.get(name)        |
   |   |              ApprovalPolicy.allows(risk)   |
   |   |              tool.handler(arguments)       |
   |   |              clip_output(result)           |
   |   |              append as a tool message      |
   |   +--------------------------------------------+
   v
answer printed to the operator
```

Tool errors, denied approvals and unknown tool names are returned to the model
as text so it can recover. Configuration errors, model endpoint errors and the
step limit end the run with a message on stderr and exit code 1.

## Modules

| Module | Responsibility | Depends on |
| --- | --- | --- |
| `errors` | exception types | nothing |
| `config` | read TOML and environment into a frozen `Config` | `errors` |
| `safety` | `Risk` tiers and `ApprovalPolicy` | nothing |
| `llm.base` | `Message`, `ToolCall`, `ToolSpec`, the `ChatModel` protocol | nothing |
| `llm.openai_compat` | HTTP client for chat completions | `llm.base`, `errors`, `httpx` |
| `docker_cli` | run the `docker` binary through an injectable runner | `errors` |
| `tools.base` | `Tool`, `ToolRegistry`, `clip_output` | `llm.base`, `safety`, `errors` |
| `tools.containers` | the container tools | `tools.base`, `docker_cli`, `safety` |
| `agent` | the request loop | `llm.base`, `tools.base`, `safety`, `errors` |
| `cli` | parse arguments and wire the pieces together | everything |

Dependencies point one way. `agent` knows nothing about Docker or HTTP. Tools
know nothing about the model. Only `cli` knows about every piece.

## Seams

Each external effect sits behind one small interface, which is what makes the
unit tests fast and offline.

| Effect | Interface | Real implementation | Test double |
| --- | --- | --- | --- |
| Model endpoint | `ChatModel` protocol | `OpenAICompatModel` | `ScriptedModel` |
| HTTP | `httpx` transport | network | `httpx.MockTransport` |
| Processes | `Runner` callable | `run_subprocess` | `FakeRunner` |
| Operator approval | `Confirm` callable | `prompt_operator` | a lambda |

## Extending

- **A tool:** follow [adding-a-tool.md](adding-a-tool.md).
- **A model API that is not OpenAI-compatible:** add a module in `llm/` with
  a class that satisfies `ChatModel`, and select it in `cli.build_agent`.
- **A new kind of target, such as SSH:** add a runner that satisfies `Runner`
  and pass it to `DockerCli`.

## Invariants

- `subprocess` is imported in `docker_cli` only.
- `httpx` is imported in `llm/openai_compat` only.
- Inside the package, `input` and `print` are called in `cli` only.
- A handler receives arguments exactly as the model sent them and validates
  them before use.
- A tool result is always a non-empty string.
