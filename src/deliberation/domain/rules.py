"""Admission of the Critic's new Challenges, and the ID slots they occupy.

Admission is one ordered list of rules (:data:`ADMISSION_RULES`); each rule
returns its own rejection message or ``None``. The first rule to reject wins.

Every new Challenge in a turn reserves the next ``C`` ID in order, whether it
is admitted or dropped, so the assigned IDs line up with the turn's Challenges
and a dropped one leaves a visible gap (ticket 01).
"""

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass

from deliberation.domain.turns import NewChallenge


@dataclass(frozen=True)
class ChallengeRules:
    per_round_limit: int = 3
    late_round: int = 3


@dataclass(frozen=True)
class ProposalRules:
    """How much the Proposer may put on the table. An opening that proposes
    everything leaves nothing to defend, and an item that grows with every
    revision turns each answer into a rewrite the model then skips. Over the
    limit, the turn is asked again once and then accepted as it is."""

    opening_item_limit: int = 10
    item_word_limit: int = 60

    def problems(self, opening: bool, texts: Sequence[tuple[str, str]]) -> list[str]:
        """What a Proposer turn must fix: `texts` pairs a label (an item's kind
        or the Challenge a revision answers) with the text proposed."""
        found: list[str] = []
        if opening and len(texts) > self.opening_item_limit:
            found.append(
                f"It proposed {len(texts)} items; the opening Proposal holds at most "
                f"{self.opening_item_limit}. Keep the ones that carry a decision, merge or "
                "drop the rest."
            )
        long = [label for label, text in texts if len(text.split()) > self.item_word_limit]
        if long:
            found.append(
                f"Items over {self.item_word_limit} words ({', '.join(long)}): a Ledger Item "
                "states one decision briefly. Shorten each, and move a second rule into its "
                "own item."
            )
        return found


@dataclass
class _RuleContext:
    round_number: int
    existing_ids: frozenset[str]
    changed_this_round: frozenset[str]
    rules: ChallengeRules
    admitted_so_far: int = 0


@dataclass(frozen=True)
class AdmissionRule:
    name: str
    reject: Callable[[NewChallenge, _RuleContext], str | None]


def _target_or_gap(c: NewChallenge, ctx: _RuleContext) -> str | None:
    if not c.target and not c.gap:
        return "a Challenge must target a Ledger Item or name a gap"
    return None


def _target_exists(c: NewChallenge, ctx: _RuleContext) -> str | None:
    if c.target and c.target not in ctx.existing_ids:
        return f"target '{c.target}' is not an existing Ledger Item"
    return None


def _per_round_limit(c: NewChallenge, ctx: _RuleContext) -> str | None:
    if ctx.admitted_so_far >= ctx.rules.per_round_limit:
        return f"per-Round limit of {ctx.rules.per_round_limit} new Challenges reached"
    return None


def _late_round_severity(c: NewChallenge, ctx: _RuleContext) -> str | None:
    if ctx.round_number >= ctx.rules.late_round and c.severity != "blocking":
        return f"from Round {ctx.rules.late_round} onward a new Challenge must be blocking"
    return None


def _late_round_targeting(c: NewChallenge, ctx: _RuleContext) -> str | None:
    if ctx.round_number >= ctx.rules.late_round and (
        not c.target or c.target not in ctx.changed_this_round
    ):
        return (
            f"from Round {ctx.rules.late_round} onward a new Challenge must target "
            "an item changed this Round"
        )
    return None


ADMISSION_RULES: tuple[AdmissionRule, ...] = (
    AdmissionRule("target_or_gap", _target_or_gap),
    AdmissionRule("target_exists", _target_exists),
    AdmissionRule("per_round_limit", _per_round_limit),
    AdmissionRule("late_round_severity", _late_round_severity),
    AdmissionRule("late_round_targeting", _late_round_targeting),
)


@dataclass(frozen=True)
class AdmissionDecision:
    id: str
    challenge: NewChallenge
    rejection: str | None = None


def admit_new_challenges(
    new_challenges: Sequence[NewChallenge],
    *,
    start_number: int,
    existing_ids: Collection[str],
    changed_this_round: Collection[str],
    round_number: int,
    rules: ChallengeRules,
) -> tuple[AdmissionDecision, ...]:
    """Reserve a ``C`` ID per Challenge and admit or reject it in turn order."""
    ctx = _RuleContext(
        round_number=round_number,
        existing_ids=frozenset(existing_ids),
        changed_this_round=frozenset(changed_this_round),
        rules=rules,
    )
    decisions: list[AdmissionDecision] = []
    for offset, challenge in enumerate(new_challenges):
        reserved_id = f"C{start_number + offset}"
        rejection = next(
            (msg for rule in ADMISSION_RULES if (msg := rule.reject(challenge, ctx)) is not None),
            None,
        )
        if rejection is None:
            ctx.admitted_so_far += 1
        decisions.append(AdmissionDecision(reserved_id, challenge, rejection))
    return tuple(decisions)
