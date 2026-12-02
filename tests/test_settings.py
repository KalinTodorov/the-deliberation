"""The shipped configuration files: each loads, validates and points at real
files, so switching profile with --config is all a run needs."""

from pathlib import Path

import pytest

from deliberation.application.config import RoleConfig
from deliberation.infrastructure.errors import SetupError
from deliberation.infrastructure.inputs import FilePromptRepository
from deliberation.infrastructure.settings import load_settings

CONFIG = Path(__file__).resolve().parent.parent / "config"


@pytest.mark.parametrize("name", ["engine.yaml", "engine.strong.yaml"])
def test_a_shipped_configuration_loads_and_points_at_real_files(name: str):
    settings = load_settings(CONFIG / name)
    assert settings.system_context.is_file()
    FilePromptRepository(settings.prompts)  # fails if any role's prompt is missing


def test_the_strong_profile_runs_on_paid_models():
    engine = load_settings(CONFIG / "engine.strong.yaml").engine
    assert not any(
        role.model.endswith(":free") for role in (engine.proposer, engine.critic, engine.summarizer)
    )


def test_the_default_profile_offers_live_runs_a_free_and_a_paid_model_set():
    model_sets = load_settings(CONFIG / "engine.yaml").model_sets

    assert list(model_sets) == ["free", "paid"]
    assert all(model.endswith(":free") for model in model_sets["free"].values())
    assert set(model_sets["paid"].values()) == {"deepseek/deepseek-v4.1-flash-1017"}


@pytest.mark.parametrize("name", ["engine.yaml", "engine.strong.yaml"])
def test_the_grader_runs_at_zero_on_deepseek(name: str):
    grader = load_settings(CONFIG / name).engine.grader

    assert grader == RoleConfig("deepseek/deepseek-v4.1-flash-1017", 0.0)


def test_the_grader_comes_from_another_model_family_than_the_configured_debate():
    # The baseline Eval runs on the configured models, so no model grades its
    # own work there. The paid set is DeepSeek too: an Eval on it self-grades.
    settings = load_settings(CONFIG / "engine.yaml")
    debate = {m.split("/")[0] for m in settings.engine.models().values()}

    assert settings.engine.grader.model.split("/")[0] not in debate


def test_a_model_set_replaces_the_debate_models_and_overrides_still_win():
    settings = load_settings(CONFIG / "engine.yaml", ["critic.model=x/critic"], model_set="paid")

    assert settings.engine.models() == {
        "proposer": "deepseek/deepseek-v4.1-flash-1017",
        "critic": "x/critic",
        "summarizer": "deepseek/deepseek-v4.1-flash-1017",
    }
    assert settings.engine.grader.model == "deepseek/deepseek-v4.1-flash-1017"
    assert settings.engine.proposer.temperature == 0.7


def test_an_unknown_model_set_is_a_setup_error_naming_the_known_ones():
    with pytest.raises(
        SetupError, match=r"No model set 'cheap' is configured \(known: free, paid\)"
    ):
        load_settings(CONFIG / "engine.yaml", model_set="cheap")
