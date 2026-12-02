"""The agent prompts (ticket 05): full documents apart from the code, carrying
every behavioural rule, while the briefings carry only per-Round facts."""

from pathlib import Path

import pytest

from deliberation.application.config import EngineConfig
from deliberation.application.service import DeliberationService
from deliberation.infrastructure.errors import SetupError
from deliberation.infrastructure.inputs import FilePromptRepository
from fakes import RecordingSink, ScriptedLlm
from scripts import REQUEST, SATISFIED_IN_ROUND_2, SYSTEM_CONTEXT

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def shipped_prompts() -> FilePromptRepository:
    return FilePromptRepository(PROMPTS)


def test_each_prompt_states_incentives_a_quality_bar_and_turn_examples():
    prompts = shipped_prompts()
    for role in ("proposer", "critic", "summarizer"):
        text = prompts.get(role).lower()
        assert "incentive" in text, f"the {role} prompt does not state its incentives"
        assert "quality bar" in text, f"the {role} prompt does not state its quality bar"
        assert "good" in text and "bad" in text, f"the {role} prompt lacks good/bad examples"


def test_the_critic_prompt_lists_the_crm_risks_to_probe():
    critic = shipped_prompts().get("critic").lower()
    for risk in (
        "confidentiality",
        "visibility",
        "lifecycle",
        "100 countries",
        "dormant",
        "threshold",
        "false positive",
    ):
        assert risk in critic, f"the Critic prompt does not mention {risk}"


def test_a_missing_prompt_fails_at_start_up(tmp_path: Path):
    (tmp_path / "proposer.md").write_text("You are the Proposer.", encoding="utf-8")
    (tmp_path / "critic.md").write_text("You are the Critic.", encoding="utf-8")
    with pytest.raises(SetupError, match="summarizer"):
        FilePromptRepository(tmp_path)


def test_briefings_state_facts_and_leave_the_guidance_to_the_prompts():
    prompts = shipped_prompts()
    llm = ScriptedLlm(SATISFIED_IN_ROUND_2)
    service = DeliberationService(llm, prompts, [RecordingSink()], EngineConfig())
    service.run(REQUEST, SYSTEM_CONTEXT)
    proposer_1, critic_1, proposer_2, critic_2, summarizer = llm.calls

    # Every call carries its role's shipped prompt, not a paraphrase in code.
    assert [c.system_prompt for c in llm.calls] == [
        prompts.get(role) for role in ("proposer", "critic", "proposer", "critic", "summarizer")
    ]

    # The Proposer is told which Challenges are open, not how to answer them.
    assert "Open Challenges: C1, C2, C3" in proposer_2.briefing
    assert "defend / revise / concede" not in proposer_2.briefing
    assert "defend" in prompts.get("proposer").lower()

    # The Critic gets the Round's rules as facts, not instructions.
    assert "Round 1 rules: at most 3 new Challenges" in critic_1.briefing
    assert "Satisfaction Signal not allowed yet" in critic_1.briefing
    assert "Open Challenges needing verdicts: C1, C2, C3" in critic_2.briefing
    assert "give a verdict" not in critic_2.briefing
    assert "verdict" in prompts.get("critic").lower()

    # The opening Proposal has no Challenges and no Critic turn to answer.
    assert "Open Challenges: none" in proposer_1.briefing
    assert "Critic's latest turn" not in proposer_1.briefing
    assert "Termination Reason: satisfied" in summarizer.briefing
