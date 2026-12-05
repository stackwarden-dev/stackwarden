from __future__ import annotations

from pathlib import Path

import pytest

from stackwarden import config as config_module
from stackwarden.config import DEFAULT_BASE_URL, Config, load_config
from stackwarden.errors import ConfigError


def write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_env_alone_is_enough(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config_module, "DEFAULT_CONFIG_PATH", tmp_path / "missing.toml")

    config = load_config(env={"STACKWARDEN_MODEL": "qwen3"})

    assert config == Config(model="qwen3", base_url=DEFAULT_BASE_URL)


def test_default_path_is_read_when_present(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = write_config(tmp_path, 'model = "from-default"\n')
    monkeypatch.setattr(config_module, "DEFAULT_CONFIG_PATH", path)

    assert load_config(env={}).model == "from-default"


def test_file_values_are_loaded(tmp_path: Path) -> None:
    path = write_config(
        tmp_path,
        'model = "llama"\nbase_url = "http://box:8080/v1"\nmax_steps = 5\n',
    )

    config = load_config(path, env={})

    assert config.model == "llama"
    assert config.base_url == "http://box:8080/v1"
    assert config.max_steps == 5


def test_env_overrides_file_and_is_coerced(tmp_path: Path) -> None:
    path = write_config(tmp_path, 'model = "llama"\nmax_steps = 5\n')
    env = {
        "STACKWARDEN_MODEL": "other",
        "STACKWARDEN_MAX_STEPS": "3",
        "STACKWARDEN_REQUEST_TIMEOUT": "7.5",
        "STACKWARDEN_API_KEY": "secret",
    }

    config = load_config(path, env=env)

    assert config.model == "other"
    assert config.max_steps == 3
    assert config.request_timeout == 7.5
    assert config.api_key == "secret"


def test_empty_env_value_is_ignored(tmp_path: Path) -> None:
    path = write_config(tmp_path, 'model = "llama"\n')

    assert load_config(path, env={"STACKWARDEN_MODEL": ""}).model == "llama"


def test_missing_model_is_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, 'base_url = "http://box/v1"\n')

    with pytest.raises(ConfigError, match="no model configured"):
        load_config(path, env={})


def test_explicit_path_must_exist(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="config file not found"):
        load_config(tmp_path / "absent.toml", env={})


def test_invalid_toml_is_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, "model = \n")

    with pytest.raises(ConfigError, match="invalid TOML"):
        load_config(path, env={})


def test_unknown_keys_are_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, 'model = "llama"\nmodle = "typo"\n')

    with pytest.raises(ConfigError, match=r"unknown keys.*modle"):
        load_config(path, env={})


def test_uncoercible_value_is_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, 'model = "llama"\n')

    with pytest.raises(ConfigError, match="invalid value for max_steps"):
        load_config(path, env={"STACKWARDEN_MAX_STEPS": "many"})


@pytest.mark.parametrize("name", ["max_steps", "max_output_chars", "request_timeout"])
def test_limits_must_be_positive(tmp_path: Path, name: str) -> None:
    path = write_config(tmp_path, f'model = "llama"\n{name} = 0\n')

    with pytest.raises(ConfigError, match=f"{name} must be greater than zero"):
        load_config(path, env={})
