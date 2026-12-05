from __future__ import annotations

import os
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from stackwarden.errors import ConfigError

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_CONFIG_PATH = Path("~/.config/stackwarden/config.toml")
ENV_PREFIX = "STACKWARDEN_"

_FIELD_TYPES: dict[str, Callable[[Any], Any]] = {
    "model": str,
    "base_url": str,
    "api_key": str,
    "max_steps": int,
    "max_output_chars": int,
    "request_timeout": float,
}
_POSITIVE_FIELDS = ("max_steps", "max_output_chars", "request_timeout")


@dataclass(frozen=True)
class Config:
    model: str
    base_url: str = DEFAULT_BASE_URL
    api_key: str | None = None
    max_steps: int = 12
    max_output_chars: int = 4000
    request_timeout: float = 120.0


def load_config(path: Path | None = None, env: Mapping[str, str] | None = None) -> Config:
    source = os.environ if env is None else env
    values = {**_read_file(path), **_read_env(source)}
    return _build(values)


def _read_file(path: Path | None) -> dict[str, Any]:
    if path is None:
        default = DEFAULT_CONFIG_PATH.expanduser()
        return _parse_file(default) if default.is_file() else {}
    if not path.is_file():
        raise ConfigError(f"config file not found: {path}")
    return _parse_file(path)


def _parse_file(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {path}: {exc}") from exc
    unknown = sorted(set(data) - set(_FIELD_TYPES))
    if unknown:
        raise ConfigError(f"unknown keys in {path}: {', '.join(unknown)}")
    return data


def _read_env(env: Mapping[str, str]) -> dict[str, Any]:
    values = {}
    for name in _FIELD_TYPES:
        raw = env.get(ENV_PREFIX + name.upper())
        if raw:
            values[name] = raw
    return values


def _build(values: Mapping[str, Any]) -> Config:
    if not values.get("model"):
        raise ConfigError(
            f"no model configured: set {ENV_PREFIX}MODEL or add `model` to the config file"
        )
    coerced = {name: _coerce(name, value) for name, value in values.items()}
    for name in _POSITIVE_FIELDS:
        if name in coerced and coerced[name] <= 0:
            raise ConfigError(f"{name} must be greater than zero")
    return Config(**coerced)


def _coerce(name: str, value: Any) -> Any:
    try:
        return _FIELD_TYPES[name](value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"invalid value for {name}: {value!r}") from exc
