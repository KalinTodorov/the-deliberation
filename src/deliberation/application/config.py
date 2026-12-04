"""Engine configuration: models, temperatures and the termination and
Challenge rules, in one place (SPEC). Loading from YAML/.env is infrastructure.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from deliberation.domain.rules import ChallengeRules, ProposalRules
from deliberation.domain.termination import TerminationConfig


@dataclass(frozen=True)
class RoleConfig:
    model: str
    temperature: float


@dataclass(frozen=True)
class EngineConfig:
    proposer: RoleConfig = field(
        default_factory=lambda: RoleConfig("anthropic/claude-haiku-5.5", 0.7)
    )
    critic: RoleConfig = field(default_factory=lambda: RoleConfig("openai/gpt-4.1-mini", 0.7))
    summarizer: RoleConfig = field(
        default_factory=lambda: RoleConfig("anthropic/claude-haiku-5.5", 0.0)
    )
    # Grades finished Decision Documents in an Eval; no part in the debate.
    grader: RoleConfig = field(
        default_factory=lambda: RoleConfig("deepseek/deepseek-v4.1-flash-1017", 0.0)
    )
    termination: TerminationConfig = field(default_factory=TerminationConfig)
    challenge_rules: ChallengeRules = field(default_factory=ChallengeRules)
    proposal_rules: ProposalRules = field(default_factory=ProposalRules)

    def models(self) -> dict[str, str]:
        """The models of the Deliberation's three roles (not the Grader's)."""
        return {
            "proposer": self.proposer.model,
            "critic": self.critic.model,
            "summarizer": self.summarizer.model,
        }

    def with_models(self, models: Mapping[str, str]) -> "EngineConfig":
        """This configuration on ``models``, a model for every role;
        temperatures and rules are kept."""
        return replace(
            self,
            proposer=replace(self.proposer, model=models["proposer"]),
            critic=replace(self.critic, model=models["critic"]),
            summarizer=replace(self.summarizer, model=models["summarizer"]),
        )
