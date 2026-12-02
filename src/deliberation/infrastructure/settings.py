"""Settings: the configuration file, CLI overrides, and the environment
(SPEC user stories 8-10).

The configuration file holds everything tunable (models, temperatures, the
termination and Challenge rules, where the System Context and prompts live).
The API key never goes in it: it comes from the environment or a ``.env``
file, and the process environment wins.
"""

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from deliberation.application.config import EngineConfig
from deliberation.infrastructure.errors import SetupError

API_KEY_VARIABLE = "OPENROUTER_API_KEY"


@dataclass(frozen=True)
class Settings:
    """Where the System Context and prompts live, and the engine's own
    configuration, validated against the domain's types."""

    system_context: Path
    prompts: Path
    engine: EngineConfig


PATH_KEYS = ("system_context", "prompts")


class _EngineSection(BaseModel):
    """Validates everything but the paths as an EngineConfig. Forbidding extra
    keys here reaches the nested config types too, so a misspelt setting at
    any depth is an error rather than silently ignored."""

    model_config = ConfigDict(extra="forbid")
    engine: EngineConfig


def _apply_override(data: dict[str, Any], override: str) -> None:
    """Apply one ``dotted.key=value`` override; the value is read as YAML, so
    ``4`` is a number and ``openai/gpt-4.1`` a string."""
    key, sep, raw = override.partition("=")
    if not sep or not key:
        raise SetupError(f"Override '{override}' must look like section.key=value")
    *parents, leaf = key.split(".")
    node = data
    for part in parents:
        child = node.setdefault(part, {})
        if not isinstance(child, dict):
            raise SetupError(f"Override '{override}': '{part}' is not a section")
        node = child
    node[leaf] = yaml.safe_load(raw)


def load_settings(path: Path, overrides: Sequence[str] = ()) -> Settings:
    """Read the configuration file, apply the overrides in order, and validate.
    Relative paths in the file are relative to the file itself."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        raise SetupError(f"Configuration file {path} not found; pass --config PATH") from None
    except yaml.YAMLError as error:
        raise SetupError(f"Configuration file {path} is not valid YAML: {error}") from error
    if not isinstance(data, dict):
        raise SetupError(f"Configuration file {path} must be a mapping of settings")
    for override in overrides:
        _apply_override(data, override)
    missing = [key for key in PATH_KEYS if not data.get(key)]
    if missing:
        raise SetupError(f"{path} must set {' and '.join(missing)}")
    try:
        engine = _EngineSection.model_validate(
            {"engine": {k: v for k, v in data.items() if k not in PATH_KEYS}}
        ).engine
    except ValidationError as error:
        problems = "\n".join(
            f"  {'.'.join(str(part) for part in e['loc'][1:])}: {e['msg']}" for e in error.errors()
        )
        raise SetupError(f"Invalid settings in {path} (or its overrides):\n{problems}") from error
    base = path.parent
    return Settings(
        system_context=base / data["system_context"],
        prompts=base / data["prompts"],
        engine=engine,
    )


def read_dotenv(path: Path) -> dict[str, str]:
    """Read ``KEY=value`` lines, skipping blanks and comments; quotes around
    a value are dropped. A missing file is simply empty."""
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.removeprefix("export ").partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def load_environment(dotenv: Path = Path(".env")) -> dict[str, str]:
    """The ``.env`` file's values, overridden by the process environment."""
    return {**read_dotenv(dotenv), **os.environ}


def optional_api_key(env: Mapping[str, str]) -> str | None:
    """The API key, or None when it is unset or blank."""
    return env.get(API_KEY_VARIABLE, "").strip() or None


def require_api_key(env: Mapping[str, str]) -> str:
    key = optional_api_key(env)
    if key is None:
        raise SetupError(
            f"{API_KEY_VARIABLE} is not set. Get a key at https://openrouter.ai/keys, "
            f"then copy .env.example to .env and fill it in, or export {API_KEY_VARIABLE}."
        )
    return key
