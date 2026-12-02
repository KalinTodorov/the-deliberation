"""Engine configuration: models, temperatures and the termination and
Challenge rules, in one place (SPEC). Loading from YAML/.env is infrastructure.
"""

from dataclasses import dataclass, field

from deliberation.domain.rules import ChallengeRules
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
    termination: TerminationConfig = field(default_factory=TerminationConfig)
    challenge_rules: ChallengeRules = field(default_factory=ChallengeRules)

    def models(self) -> dict[str, str]:
        return {
            "proposer": self.proposer.model,
            "critic": self.critic.model,
            "summarizer": self.summarizer.model,
        }
