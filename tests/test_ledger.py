"""Ledger enforcement at the domain seam: illegal actions are dropped and
reported, unanswered Challenges and weak concessions are applied but flagged,
and fates follow the SPEC's precedence (ADR 0002)."""

import pytest

from deliberation.domain.ledger import ChallengeStatus, ItemStatus, Ledger, fate_of
from deliberation.domain.rules import ChallengeRules
from deliberation.domain.turns import (
    ChallengeResponse,
    Confidence,
    NewChallenge,
    NewItem,
    ProposerTurn,
)

STRONG_ARGUMENT = "Separate loan and grant leads show one contact per ministry cannot hold."


def proposer_turn(*responses: ChallengeResponse, new_items: list[NewItem] | None = None):
    return ProposerTurn(
        responses=list(responses),
        new_items=new_items or [],
        message="A Proposer turn.",
        confidence=Confidence(score=0.5, reason="steady"),
    )


def respond(challenge_id: str, action: str, argument: str = STRONG_ARGUMENT, replacement=None):
    return ChallengeResponse(
        challenge_id=challenge_id,
        action=action,  # type: ignore[arg-type]
        argument=argument,
        replacement=replacement,
    )


def new_challenge(target: str | None = "S1", gap: str | None = None) -> NewChallenge:
    return NewChallenge(
        target=target,
        gap=gap,
        severity="blocking",
        challenge="What happens when the contact changes ministry mid-mission?",
        scenario="A delegate moves ministry while a mission is active.",
        resolution_hint="Name the lifecycle rule for reassignment.",
    )


def ledger_in_round_2(*challenges: NewChallenge) -> Ledger:
    """S1 proposed in Round 1, the given Challenges raised against it, now Round 2."""
    ledger = Ledger()
    ledger.start_round(1)
    ledger.apply_proposer_turn(
        proposer_turn(new_items=[NewItem(kind="scope_in", text="One primary contact")])
    )
    ledger.admit_challenges(list(challenges or [new_challenge()]), ChallengeRules())
    ledger.start_round(2)
    return ledger


def kinds(violations) -> list[str]:
    return [v.kind for v in violations]


def test_a_revision_with_no_change_is_dropped_and_reported():
    ledger = ledger_in_round_2()
    violations = ledger.apply_proposer_turn(
        proposer_turn(respond("C1", "revise", replacement="One primary contact"))
    )
    assert kinds(violations) == ["no_change"]
    assert ledger.items["S1"].status == "proposed"
    assert ledger.items["S1"].revisions == []
    assert not ledger.changed_this_round


def test_a_revision_with_no_replacement_is_dropped_and_reported():
    ledger = ledger_in_round_2()
    violations = ledger.apply_proposer_turn(proposer_turn(respond("C1", "revise")))
    assert kinds(violations) == ["no_change"]
    assert not ledger.changed_this_round


def test_a_real_revision_keeps_the_id_and_its_history():
    ledger = ledger_in_round_2()
    violations = ledger.apply_proposer_turn(
        proposer_turn(respond("C1", "revise", replacement="One primary contact per ministry"))
    )
    assert violations == []
    item = ledger.items["S1"]
    assert (item.status, item.text) == ("revised", "One primary contact per ministry")
    assert [(r.round, r.text) for r in item.revisions] == [(2, item.text)]
    assert "S1" in ledger.changed_this_round


def test_defending_is_not_a_substantive_change():
    ledger = ledger_in_round_2()
    ledger.apply_proposer_turn(proposer_turn(respond("C1", "defend")))
    assert ledger.items["S1"].status == "defended"
    assert not ledger.changed_this_round


def test_a_concession_on_a_gap_is_a_substantive_change():
    ledger = ledger_in_round_2(new_challenge(target=None, gap="No confidentiality rule"))
    ledger.apply_proposer_turn(proposer_turn(respond("C1", "concede")))
    assert "C1" in ledger.changed_this_round
    assert ledger.items["S1"].status == "proposed"  # a gap withdraws nothing


def test_a_concession_on_an_item_withdraws_it():
    ledger = ledger_in_round_2()
    ledger.apply_proposer_turn(proposer_turn(respond("C1", "concede")))
    item = ledger.items["S1"]
    assert (item.status, item.withdrawn_by) == ("withdrawn", "C1")


def test_an_unanswered_challenge_is_flagged():
    ledger = ledger_in_round_2(new_challenge(), new_challenge())
    violations = ledger.apply_proposer_turn(proposer_turn(respond("C1", "defend")))
    assert kinds(violations) == ["unanswered_challenge"]
    assert violations[0].item_id == "C2"


def test_a_weak_concession_is_applied_but_flagged():
    ledger = ledger_in_round_2()
    violations = ledger.apply_proposer_turn(
        proposer_turn(respond("C1", "concede", argument="Fair point, conceded."))
    )
    assert kinds(violations) == ["weak_concession"]
    assert ledger.items["S1"].status == "withdrawn"  # applied all the same


def test_answering_an_unknown_challenge_is_dropped_and_reported():
    ledger = ledger_in_round_2()
    violations = ledger.apply_proposer_turn(
        proposer_turn(respond("C1", "defend"), respond("C9", "concede"))
    )
    assert kinds(violations) == ["unknown_id"]
    assert violations[0].item_id == "C9"


def test_a_new_item_linking_an_unknown_challenge_is_reported_and_unlinked():
    ledger = Ledger()
    ledger.start_round(1)
    violations = ledger.apply_proposer_turn(
        proposer_turn(new_items=[NewItem(kind="scope_in", text="A thing", answers_challenge="C99")])
    )
    assert kinds(violations) == ["unknown_id"]
    assert ledger.items["S1"].answers_challenge is None


@pytest.mark.parametrize(
    ("status", "challenge_statuses", "fate"),
    [
        ("withdrawn", ["contested", "escalated"], "withdrawn"),
        ("revised", ["contested", "escalated"], "contested"),
        ("revised", ["escalated", "resolved"], "escalated"),
        ("revised", ["resolved"], "revised"),
        ("defended", ["resolved"], "upheld"),
        ("proposed", [], "accepted"),
    ],
)
def test_fate_follows_the_precedence_order(
    status: ItemStatus, challenge_statuses: list[ChallengeStatus], fate: str
):
    assert fate_of(status, challenge_statuses) == fate
