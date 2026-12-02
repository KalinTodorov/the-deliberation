"""The shipped configuration files: each loads, validates and points at real
files, so switching profile with --config is all a run needs."""

from pathlib import Path

import pytest

from deliberation.infrastructure.inputs import FilePromptRepository
from deliberation.infrastructure.settings import load_settings

CONFIG = Path(__file__).resolve().parent.parent / "config"


@pytest.mark.parametrize("name", ["engine.yaml", "engine.strong.yaml"])
def test_a_shipped_configuration_loads_and_points_at_real_files(name: str):
    settings = load_settings(CONFIG / name)
    assert settings.system_context.is_file()
    FilePromptRepository(settings.prompts)  # fails if any role's prompt is missing


def test_the_strong_profile_puts_the_critic_on_another_model_family():
    engine = load_settings(CONFIG / "engine.strong.yaml").engine
    # The provider prefix of an OpenRouter model ID names its family.
    assert engine.critic.model.split("/")[0] != engine.proposer.model.split("/")[0]
    assert not any(
        role.model.endswith(":free") for role in (engine.proposer, engine.critic, engine.summarizer)
    )


def test_the_default_profile_offers_live_runs_a_free_and_a_paid_model_set():
    model_sets = load_settings(CONFIG / "engine.yaml").model_sets

    assert list(model_sets) == ["free", "paid"]
    assert all(model.endswith(":free") for model in model_sets["free"].values())
    assert set(model_sets["paid"].values()) == {"deepseek/deepseek-v4.1-flash-1017"}
