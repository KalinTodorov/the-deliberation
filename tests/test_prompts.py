"""The agent prompts (ticket 05) live in documents apart from the code and
carry every behavioural rule; the briefings carry only per-Round facts. Prompt
wording itself is not tested (SPEC): real runs are the evidence for that."""

from pathlib import Path

import pytest

from deliberation.application.config import EngineConfig
from deliberation.application.service import DeliberationService
from deliberation.infrastructure.errors import SetupError
from deliberation.infrastructure.inputs import FilePromptRepository
from fakes import RecordingSink, ScriptedLlm
from scripts import REQUEST, SATISFIED_IN_ROUND_2, SYSTEM_CONTEXT

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def test_a_missing_prompt_fails_at_start_up(tmp_path: Path):
    (tmp_path / "proposer.md").write_text("You are the Proposer.", encoding="utf-8")
    (tmp_path / "critic.md").write_text("You are the Critic.", encoding="utf-8")
    with pytest.raises(SetupError, match="summarizer"):
        FilePromptRepository(tmp_path)


def test_briefings_state_facts_and_leave_the_guidance_to_the_prompts():
    prompts = FilePromptRepository(PROMPTS)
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

    # The Critic gets the Round's rules as facts, not instructions.
    assert "Round 1 rules: at most 3 new Challenges" in critic_1.briefing
    assert "Satisfaction Signal not allowed before Round 2" in critic_1.briefing
    assert "Open Challenges needing verdicts: C1, C2, C3" in critic_2.briefing
    assert "give a verdict" not in critic_2.briefing

    # The opening Proposal has no Challenges and no Critic turn to answer.
    assert "Open Challenges: none" in proposer_1.briefing
    assert "Critic's latest turn" not in proposer_1.briefing
    assert "Termination Reason: satisfied" in summarizer.briefing


def test_the_critic_is_not_told_the_signal_is_barred_by_challenges_it_may_resolve():
    # The signal is judged after the Critic's verdicts, so Blocking Challenges
    # open before its turn do not bar it: this script resolves them and signals
    # in Round 2, and the engine accepts that.
    llm = ScriptedLlm(SATISFIED_IN_ROUND_2)
    service = DeliberationService(
        llm, FilePromptRepository(PROMPTS), [RecordingSink()], EngineConfig()
    )
    service.run(REQUEST, SYSTEM_CONTEXT)
    critic_2 = llm.calls[3]
    assert "[blocking, open]" in critic_2.briefing
    assert "Satisfaction Signal possible this Round" in critic_2.briefing


def test_the_grader_prompt_loads_with_the_agents_prompts():
    assert FilePromptRepository(PROMPTS).get("grader")
