"""Settings: the configuration file, CLI overrides, and the environment.

The configuration file holds everything tunable (models, temperatures, the
termination and Challenge rules, where the System Context and prompts live).
The API key never goes in it: it comes from the environment or a ``.env``
file, and the process environment wins.
"""

import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from deliberation.application.config import EngineConfig, RoleConfig
from deliberation.domain.rules import ChallengeRules
from deliberation.domain.termination import TerminationConfig

API_KEY_VARIABLE = "OPENROUTER_API_KEY"


class SetupError(Exception):
    """Something the engineer must fix before a run can start. The message
    says what and how."""


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    system_context: Path
    prompts: Path
    proposer: RoleConfig
    critic: RoleConfig
    summarizer: RoleConfig
    termination: TerminationConfig = TerminationConfig()
    challenges: ChallengeRules = ChallengeRules()

    def engine_config(self) -> EngineConfig:
        return EngineConfig(
            proposer=self.proposer,
            critic=self.critic,
            summarizer=self.summarizer,
            termination=self.termination,
            challenge_rules=self.challenges,
        )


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
    try:
        settings = Settings.model_validate(data)
    except ValidationError as error:
        raise SetupError(f"Invalid settings in {path} (or its overrides):\n{error}") from error
    base = path.parent
    return settings.model_copy(
        update={
            "system_context": base / settings.system_context,
            "prompts": base / settings.prompts,
        }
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


def require_api_key(env: Mapping[str, str]) -> str:
    key = env.get(API_KEY_VARIABLE, "").strip()
    if not key:
        raise SetupError(
            f"{API_KEY_VARIABLE} is not set. Get a key at https://openrouter.ai/keys, "
            f"then copy .env.example to .env and fill it in, or export {API_KEY_VARIABLE}."
        )
    return key
