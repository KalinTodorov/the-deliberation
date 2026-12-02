"""Critic new-Challenge admission: one ordered rule list, and ID slots that line
up with the turn's Challenges, leaving a gap for each dropped one (ticket 01)."""

from deliberation.domain.rules import (
    ADMISSION_RULES,
    ChallengeRules,
    admit_new_challenges,
)
from deliberation.domain.turns import NewChallenge


def challenge(
    target: str | None = "S1",
    gap: str | None = None,
    severity: str = "blocking",
) -> NewChallenge:
    return NewChallenge(
        target=target,
        gap=gap,
        severity=severity,  # type: ignore[arg-type]
        challenge="What happens when the contact changes ministry mid-mission?",
        scenario="A delegate moves ministry while a mission is active.",
        resolution_hint="Name the lifecycle rule for reassignment.",
    )


def admit(
    *challenges: NewChallenge,
    start_number: int = 1,
    existing_ids: tuple[str, ...] = ("S1", "A1"),
    changed_this_round: tuple[str, ...] = (),
    round_number: int = 1,
    rules: ChallengeRules | None = None,
):
    return admit_new_challenges(
        challenges,
        start_number=start_number,
        existing_ids=existing_ids,
        changed_this_round=changed_this_round,
        round_number=round_number,
        rules=rules or ChallengeRules(),
    )


def test_valid_challenge_is_admitted_with_the_next_id():
    decisions = admit(challenge())
    assert len(decisions) == 1
    assert decisions[0].id == "C1"
    assert decisions[0].rejection is None


def test_gap_challenge_without_a_target_is_admitted():
    decisions = admit(challenge(target=None, gap="No confidentiality rule is stated"))
    assert decisions[0].rejection is None


def test_unknown_target_is_rejected_with_its_own_message():
    decisions = admit(challenge(target="S99"))
    assert decisions[0].id == "C1"
    assert decisions[0].rejection is not None
    assert "S99" in decisions[0].rejection


def test_challenge_with_neither_target_nor_gap_is_rejected():
    decisions = admit(challenge(target=None, gap=None))
    assert decisions[0].rejection is not None


def test_ids_line_up_and_a_dropped_challenge_leaves_a_gap():
    decisions = admit(
        challenge(target="S1"),
        challenge(target="S99"),  # dropped: unknown target
        challenge(target="A1"),
    )
    assert [d.id for d in decisions] == ["C1", "C2", "C3"]
    assert decisions[0].rejection is None
    assert decisions[1].rejection is not None  # C2 is the gap
    assert decisions[2].rejection is None


def test_per_round_limit_drops_the_excess_challenges():
    decisions = admit(*[challenge() for _ in range(4)], rules=ChallengeRules(per_round_limit=3))
    admitted = [d for d in decisions if d.rejection is None]
    dropped = [d for d in decisions if d.rejection is not None]
    assert [d.id for d in admitted] == ["C1", "C2", "C3"]
    assert [d.id for d in dropped] == ["C4"]
    assert "3" in dropped[0].rejection


def test_late_round_minor_challenge_is_rejected():
    decisions = admit(challenge(severity="minor"), round_number=3)
    assert decisions[0].rejection is not None
    assert "blocking" in decisions[0].rejection


def test_late_round_challenge_must_target_an_item_changed_this_round():
    unchanged = admit(challenge(target="S1"), round_number=3, changed_this_round=())
    assert unchanged[0].rejection is not None

    changed = admit(challenge(target="S1"), round_number=3, changed_this_round=("S1",))
    assert changed[0].rejection is None


def test_late_round_gap_challenge_is_rejected_as_it_targets_no_changed_item():
    decisions = admit(challenge(target=None, gap="No confidentiality rule"), round_number=3)
    assert decisions[0].rejection is not None
    assert "changed this Round" in decisions[0].rejection


def test_each_rule_carries_its_own_rejection_message():
    cases = [
        admit(challenge(target="S99")),  # existing target
        admit(*[challenge() for _ in range(4)]),  # per-round limit (4th)
        admit(challenge(severity="minor"), round_number=3),  # late severity
        admit(challenge(target="A1"), round_number=3, changed_this_round=()),  # late targeting
    ]
    messages = [
        cases[0][0].rejection,
        cases[1][3].rejection,
        cases[2][0].rejection,
        cases[3][0].rejection,
    ]
    assert all(m is not None for m in messages)
    assert len(set(messages)) == 4


def test_admission_rules_are_one_ordered_list():
    assert len(ADMISSION_RULES) >= 4
    assert all(rule.name and callable(rule.reject) for rule in ADMISSION_RULES)
