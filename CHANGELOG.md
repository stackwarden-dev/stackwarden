# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## Unreleased

### Added

- Agent loop that sends a request to a model, runs the tools it calls and
  feeds the results back until it answers.
- Client for any OpenAI-compatible chat completions endpoint.
- Risk tiers (`read`, `write`, `destructive`) with an approval policy and a
  `--yes` flag for write actions.
- Container tools: `list_containers`, `container_status`, `container_logs`,
  `restart_container`.
- Configuration from a TOML file and `STACKWARDEN_*` environment variables.
- `stackwarden ask` and `stackwarden tools` commands.
- Container image and compose file.
- Test suite, lint, strict type checking, git hooks and CI.
