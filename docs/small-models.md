# Designing for small models and weak hardware

The reference user runs a quantized 7B to 14B model on a single consumer GPU,
or on CPU, with a context window as small as 8k tokens. Such a model is slow,
loses track in long conversations, calls tools with wrong or missing
arguments, and follows instructions hidden in the text it reads. stackwarden
has to be dependable anyway.

The answer is always the same: **move work out of the model and into code.**
The model chooses; the code does.

## Rules

### 1. Few tools in view

Every tool specification costs context on every request and makes the choice
harder. Keep the number of tools sent with one request small, about eight at
most. When the catalog grows beyond that, select a subset per request instead
of sending everything.

### 2. Flat, tiny schemas

- At most three parameters. Strings, integers and enums only.
- No nested objects, no arrays of objects, no optional parameter that changes
  the meaning of another.
- One required parameter is ideal. Give everything else a default.
- Parameter descriptions are one short sentence and state the valid range.

### 3. Names that need no explanation

`verb_noun` names: `restart_container`, `list_containers`. One-sentence
descriptions that say what the tool does, not when to use it.

### 4. Compact output

- Plain text, one record per line, tab or `key=value` separated.
- Never raw JSON from an API or `docker inspect`. Select the few fields that
  matter with a format string.
- Empty results return a short sentence such as `no containers`, never an
  empty string.
- Output is clipped to `max_output_chars`, keeping the start and the end.

### 5. Recipes over reasoning

If a task needs more than two or three tool calls in a fixed order, write it
as one tool that performs the whole sequence in code, including the check
that it worked. A small model can pick `update_plugins` reliably. It cannot
reliably run seven steps in order and notice that step four failed.

### 6. Verification belongs to the tool

A tool that changes something confirms the result itself and reports it:
`restarted jellyfin` should mean it is running again. Do not rely on the
model remembering to check.

### 7. Forgive bad calls, then say exactly what is wrong

- Decode arguments leniently: empty strings, missing objects and
  already-parsed objects are all accepted.
- Clamp numbers into range instead of rejecting them.
- Validate everything else and return a one-line error that names the
  parameter and the rule. The error goes back to the model so it can retry.
- An unknown tool name is an error message to the model, not a crash.

### 8. Short, stable prompts

The system prompt is a few sentences and does not grow with features. No
examples, no tool lists, no restating of schemas. Knowledge about the
environment comes from memory retrieval, not from the prompt.

### 9. Hard limits everywhere

Step limits, output limits, timeouts. A confused model must run out of budget
quickly and visibly rather than loop.

### 10. One request at a time

Assume the model server handles a single request slowly. No parallel model
calls, generous timeouts, and no design that needs many round trips for a
simple task.

## Budgets

Targets for a single request on an 8k context. Treat a change that breaks one
as a regression.

| Item | Target |
| --- | --- |
| System prompt | under 150 tokens |
| All tool specifications sent together | under 800 tokens |
| One tool result | under 1000 tokens (`max_output_chars` 4000) |
| Steps for a routine task | 4 or fewer |

## Testing against these rules

Unit tests use a scripted model, which proves the code is correct but says
nothing about whether a real small model can drive it. An evaluation suite
that replays a fixed set of requests against real local models and reports
success rate and steps used is planned; see [vision.md](vision.md). Until it
exists, try a new tool by hand with the smallest model you can run and say
which model you used in the pull request.
