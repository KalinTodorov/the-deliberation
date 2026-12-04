"""Settings: the configuration file, CLI overrides, and the environment
(SPEC user stories 8-10).

The configuration file holds everything tunable (models, temperatures, the
termination and Challenge rules, where the System Context and prompts live).
The API key never goes in it: it comes from the environment or a ``.env``
file, and the process environment wins.
"""

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from deliberation.application.config import EngineConfig
from deliberation.infrastructure.errors import SetupError

API_KEY_VARIABLE = "OPENROUTER_API_KEY"


@dataclass(frozen=True)
class Settings:
    """Where the System Context and prompts live, the engine's own
    configuration, validated against the domain's types, and the named model
    sets a live run started from the viewer, or an Eval, may choose instead of
    the configured models (each names a model for every role). A set may list
    several models for the Proposer or the Critic: the first is the set's
    model, the rest are what a live run may pick instead (``model_choices``)."""

    system_context: Path
    prompts: Path
    engine: EngineConfig
    model_sets: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    model_choices: Mapping[str, Mapping[str, Sequence[str]]] = field(default_factory=dict)


PATH_KEYS = ("system_context", "prompts")
NON_ENGINE_KEYS = (*PATH_KEYS, "model_sets")


# The roles whose model a live run may pick from its model set's list.
CHOOSABLE_ROLES = ("proposer", "critic")


def _first(model: str | list[str]) -> str:
    return model if isinstance(model, str) else model[0]


class _ModelSet(BaseModel):
    """One model per role; the Proposer and the Critic may list several, the
    first being the set's model."""

    model_config = ConfigDict(extra="forbid")
    proposer: str | Annotated[list[str], Field(min_length=1)]
    critic: str | Annotated[list[str], Field(min_length=1)]
    summarizer: str

    def models(self) -> dict[str, str]:
        return {
            "proposer": _first(self.proposer),
            "critic": _first(self.critic),
            "summarizer": self.summarizer,
        }

    def choices(self) -> dict[str, list[str]]:
        return {
            role: [model] if isinstance(model, str) else list(model)
            for role, model in (("proposer", self.proposer), ("critic", self.critic))
        }


class _ModelSets(BaseModel):
    model_sets: dict[str, _ModelSet] = {}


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


def _apply_model_set(data: dict[str, Any], name: str) -> None:
    """Put the named model set's models in place of the configured ones."""
    model_sets = data.get("model_sets") or {}
    models = model_sets.get(name) if isinstance(model_sets, dict) else None
    if not isinstance(models, dict):
        known = ", ".join(model_sets) if isinstance(model_sets, dict) else ""
        raise SetupError(f"No model set '{name}' is configured (known: {known or 'none'})")
    for role, model in models.items():
        role_section = data.setdefault(role, {})
        if isinstance(role_section, dict):
            role_section["model"] = model[0] if isinstance(model, list) and model else model


def load_settings(
    path: Path, overrides: Sequence[str] = (), model_set: str | None = None
) -> Settings:
    """Read the configuration file, put the named model set's models in place
    of the configured ones, apply the overrides in order, and validate. So an
    override wins over the model set. Relative paths in the file are relative
    to the file itself."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        raise SetupError(f"Configuration file {path} not found; pass --config PATH") from None
    except yaml.YAMLError as error:
        raise SetupError(f"Configuration file {path} is not valid YAML: {error}") from error
    if not isinstance(data, dict):
        raise SetupError(f"Configuration file {path} must be a mapping of settings")
    if model_set is not None:
        _apply_model_set(data, model_set)
    for override in overrides:
        _apply_override(data, override)
    missing = [key for key in PATH_KEYS if not data.get(key)]
    if missing:
        raise SetupError(f"{path} must set {' and '.join(missing)}")
    try:
        engine = _EngineSection.model_validate(
            {"engine": {k: v for k, v in data.items() if k not in NON_ENGINE_KEYS}}
        ).engine
        model_sets = _ModelSets.model_validate(
            {"model_sets": data.get("model_sets") or {}}
        ).model_sets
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
        model_sets={name: models.models() for name, models in model_sets.items()},
        model_choices={name: models.choices() for name, models in model_sets.items()},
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
