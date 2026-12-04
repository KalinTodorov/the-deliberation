"""The Ledger: the shared, identified record of the debate (ADR 0002).

Proposal items change only through Proposer turns; Challenges only through
Critic turns. Illegal actions are dropped and reported as rule violations;
unanswered Challenges and weak concessions are applied but flagged. The
orchestrator assigns every ID — agents never invent them.
"""

from collections.abc import Collection
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from deliberation.domain.rules import ChallengeRules, admit_new_challenges
from deliberation.domain.turns import (
    ChallengeResponse,
    ChallengeVerdict,
    ItemKind,
    NewChallenge,
    NewItem,
    ProposerAction,
    ProposerTurn,
    Severity,
)

ItemStatus = Literal["proposed", "defended", "revised", "withdrawn"]
ChallengeStatus = Literal["open", "resolved", "escalated", "contested"]
Fate = Literal["withdrawn", "contested", "escalated", "revised", "upheld", "accepted"]

_PREFIX: dict[ItemKind, str] = {
    "scope_in": "S",
    "scope_out": "X",
    "assumption": "A",
    "success_criterion": "SC",
}
_WEAK_CONCESSION_WORDS = 8


@dataclass(frozen=True)
class Revision:
    round: int
    text: str


@dataclass
class ProposalItem:
    id: str
    kind: ItemKind
    text: str
    proposed_round: int
    status: ItemStatus = "proposed"
    revisions: list[Revision] = field(default_factory=list)
    answers_challenge: str | None = None
    withdrawn_by: str | None = None


@dataclass
class Challenge:
    id: str
    target: str | None
    gap: str | None
    severity: Severity
    challenge: str
    scenario: str
    resolution_hint: str
    raised_round: int
    status: ChallengeStatus = "open"
    deciding_role: str | None = None
    notes: list[str] = field(default_factory=list)
    proposer_argument: str | None = None
    proposer_action: ProposerAction | None = None


def fate_of(status: ItemStatus, challenge_statuses: Collection[ChallengeStatus]) -> Fate:
    """An item's final fate from its own status and the statuses of the
    Challenges against it, in order of precedence (SPEC): withdrawn, contested,
    escalated, revised, upheld, accepted."""
    if status == "withdrawn":
        return "withdrawn"
    if "contested" in challenge_statuses:
        return "contested"
    if "escalated" in challenge_statuses:
        return "escalated"
    if status == "revised":
        return "revised"
    return "upheld" if challenge_statuses else "accepted"


@dataclass(frozen=True)
class RuleViolation:
    kind: str
    detail: str
    item_id: str | None = None


@dataclass(frozen=True)
class DroppedChallenge:
    id: str
    reason: str


@dataclass
class AdmissionResult:
    admitted: list[Challenge] = field(default_factory=list)
    dropped: list[DroppedChallenge] = field(default_factory=list)
    violations: list[RuleViolation] = field(default_factory=list)


class Ledger:
    def __init__(self) -> None:
        self.items: dict[str, ProposalItem] = {}
        self.challenges: dict[str, Challenge] = {}
        self.round: int = 0
        self.changed_this_round: set[str] = set()
        self._counters: dict[str, int] = {p: 0 for p in (*_PREFIX.values(), "C")}

    # -- helpers ---------------------------------------------------------
    def _next_id(self, prefix: str) -> str:
        self._counters[prefix] += 1
        return f"{prefix}{self._counters[prefix]}"

    def _touch(self, item_id: str) -> None:
        self.changed_this_round.add(item_id)

    def start_round(self, number: int) -> None:
        self.round = number
        self.changed_this_round = set()

    @property
    def existing_ids(self) -> set[str]:
        return set(self.items) | set(self.challenges)

    def snapshot(self) -> dict[str, Any]:
        return {
            "round": self.round,
            "items": {k: asdict(v) for k, v in self.items.items()},
            "challenges": {k: asdict(v) for k, v in self.challenges.items()},
        }

    def open_challenges(self) -> list[Challenge]:
        return [c for c in self.challenges.values() if c.status == "open"]

    def open_blocking(self) -> list[Challenge]:
        return [c for c in self.open_challenges() if c.severity == "blocking"]

    @property
    def changed_this_round_count(self) -> int:
        return len(self.changed_this_round)

    def challenges_against(self, item_id: str) -> list[Challenge]:
        return [c for c in self.challenges.values() if c.target == item_id]

    def withdrawing_challenge(self, item: ProposalItem) -> Challenge | None:
        """The Challenge the Proposer conceded to when it withdrew the item."""
        return self.challenges.get(item.withdrawn_by) if item.withdrawn_by else None

    def fate(self, item: ProposalItem) -> Fate:
        return fate_of(item.status, [c.status for c in self.challenges_against(item.id)])

    def items_proposed_in(self, round_number: int) -> list[ProposalItem]:
        return [i for i in self.items.values() if i.proposed_round == round_number]

    # -- Proposer turn ---------------------------------------------------
    def add_item(self, new: NewItem, round_number: int) -> ProposalItem:
        item = ProposalItem(
            id=self._next_id(_PREFIX[new.kind]),
            kind=new.kind,
            text=new.text,
            proposed_round=round_number,
            answers_challenge=new.answers_challenge,
        )
        self.items[item.id] = item
        self._touch(item.id)
        return item

    def apply_proposer_turn(self, turn: ProposerTurn) -> list[RuleViolation]:
        violations: list[RuleViolation] = []
        answered: set[str] = set()
        for response in turn.responses:
            answered.add(response.challenge_id)
            violations.extend(self._apply_response(response))
        for new in turn.new_items:
            if new.answers_challenge and new.answers_challenge not in self.challenges:
                violations.append(
                    RuleViolation(
                        "unknown_id",
                        f"new item links unknown Challenge {new.answers_challenge}",
                    )
                )
                new = new.model_copy(update={"answers_challenge": None})
            self.add_item(new, self.round)
        for challenge in self.open_challenges():
            if challenge.id not in answered:
                violations.append(
                    RuleViolation(
                        "unanswered_challenge", f"{challenge.id} was not answered", challenge.id
                    )
                )
        return violations

    def _apply_response(self, response: ChallengeResponse) -> list[RuleViolation]:
        challenge = self.challenges.get(response.challenge_id)
        if challenge is None:
            return [
                RuleViolation(
                    "unknown_id",
                    f"unknown Challenge {response.challenge_id}",
                    response.challenge_id,
                )
            ]
        if challenge.status != "open":
            return [
                RuleViolation(
                    "closed_challenge",
                    f"{challenge.id} is already {challenge.status}",
                    challenge.id,
                )
            ]
        challenge.proposer_argument = response.argument
        challenge.proposer_action = response.action
        item = self.items.get(challenge.target) if challenge.target else None
        if response.action == "defend":
            # A defence never undoes an earlier revision: revised outranks upheld.
            if item is not None and item.status == "proposed":
                item.status = "defended"
            return []
        if response.action == "revise":
            if item is None:
                return [
                    RuleViolation(
                        "no_target", f"{challenge.id} has no item to revise", challenge.id
                    )
                ]
            if not response.replacement or response.replacement == item.text:
                return [
                    RuleViolation("no_change", f"revision of {item.id} makes no change", item.id)
                ]
            item.revisions.append(Revision(self.round, response.replacement))
            item.text = response.replacement
            item.status = "revised"
            self._touch(item.id)
            return []
        # concede: a substantive change even when the Challenge names a gap
        self._touch(challenge.id)
        if item is not None:
            item.status = "withdrawn"
            item.withdrawn_by = challenge.id
            self._touch(item.id)
        violations: list[RuleViolation] = []
        if len(response.argument.split()) < _WEAK_CONCESSION_WORDS:
            violations.append(
                RuleViolation(
                    "weak_concession",
                    f"concession on {challenge.id} names no convincing argument",
                    challenge.id,
                )
            )
        return violations

    # -- Critic turn -----------------------------------------------------
    def apply_verdicts(self, verdicts: list[ChallengeVerdict]) -> list[RuleViolation]:
        violations: list[RuleViolation] = []
        for verdict in verdicts:
            challenge = self.challenges.get(verdict.challenge_id)
            if challenge is None:
                violations.append(
                    RuleViolation(
                        "unknown_id",
                        f"unknown Challenge {verdict.challenge_id}",
                        verdict.challenge_id,
                    )
                )
                continue
            if challenge.status != "open":
                violations.append(
                    RuleViolation(
                        "closed_challenge",
                        f"{challenge.id} is already {challenge.status}",
                        challenge.id,
                    )
                )
                continue
            challenge.notes.append(verdict.note)
            if verdict.action == "resolve":
                challenge.status = "resolved"
                self._touch(challenge.id)
            elif verdict.action == "escalate":
                challenge.status = "escalated"
                challenge.deciding_role = verdict.deciding_role
                self._touch(challenge.id)
            # maintain keeps it open and is not a substantive change
        return violations

    def admit_challenges(
        self, new_challenges: list[NewChallenge], rules: ChallengeRules
    ) -> AdmissionResult:
        decisions = admit_new_challenges(
            new_challenges,
            start_number=self._counters["C"] + 1,
            existing_ids=self.existing_ids,
            changed_this_round=self.changed_this_round,
            round_number=self.round,
            rules=rules,
        )
        result = AdmissionResult()
        for decision in decisions:
            self._counters["C"] += 1
            if decision.rejection is not None:
                result.dropped.append(DroppedChallenge(decision.id, decision.rejection))
                result.violations.append(
                    RuleViolation("challenge_dropped", decision.rejection, decision.id)
                )
                continue
            c = decision.challenge
            challenge = Challenge(
                id=decision.id,
                target=c.target,
                gap=c.gap,
                severity=c.severity,
                challenge=c.challenge,
                scenario=c.scenario,
                resolution_hint=c.resolution_hint,
                raised_round=self.round,
            )
            self.challenges[challenge.id] = challenge
            self._touch(challenge.id)
            result.admitted.append(challenge)
        return result

    # -- closing ---------------------------------------------------------
    def escalate_remaining_minor(self) -> list[Challenge]:
        escalated = []
        for challenge in self.open_challenges():
            if challenge.severity == "minor":
                challenge.status = "escalated"
                escalated.append(challenge)
        return escalated

    def mark_open_contested(self) -> list[Challenge]:
        contested = []
        for challenge in self.open_challenges():
            challenge.status = "contested"
            contested.append(challenge)
        return contested
