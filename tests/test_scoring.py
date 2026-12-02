"""The Disagreement Score, its change between Rounds, and Confidence gaps,
called directly at the domain seam (SPEC, Scoring)."""

from deliberation.domain.scoring import confidence_gaps, score_round


def test_score_counts_two_per_open_blocking_and_one_per_open_minor():
    first = score_round(
        1,
        open_blocking=2,
        open_minor=1,
        proposer_confidence=0.5,
        critic_confidence=0.5,
        previous=None,
    )
    assert first.score == 5
    assert first.delta is None  # Round 1 has nothing to change from


def test_score_change_is_measured_from_the_previous_round():
    first = score_round(
        1,
        open_blocking=2,
        open_minor=1,
        proposer_confidence=0.5,
        critic_confidence=0.5,
        previous=None,
    )
    falling = score_round(
        2,
        open_blocking=0,
        open_minor=1,
        proposer_confidence=0.5,
        critic_confidence=0.5,
        previous=first,
    )
    rising = score_round(
        3,
        open_blocking=2,
        open_minor=0,
        proposer_confidence=0.5,
        critic_confidence=0.5,
        previous=falling,
    )
    assert (falling.score, falling.delta) == (1, -4)
    assert (rising.score, rising.delta) == (4, 3)


def test_score_of_a_settled_ledger_is_zero():
    settled = score_round(
        2,
        open_blocking=0,
        open_minor=0,
        proposer_confidence=0.9,
        critic_confidence=0.9,
        previous=None,
    )
    assert settled.score == 0
    assert settled.confidence_gaps == ()


def test_round_score_carries_both_confidences_and_its_gaps():
    scored = score_round(
        2,
        open_blocking=1,
        open_minor=0,
        proposer_confidence=0.4,
        critic_confidence=0.8,
        previous=None,
    )
    assert (scored.round, scored.proposer_confidence, scored.critic_confidence) == (2, 0.4, 0.8)
    assert len(scored.confidence_gaps) == 1


def test_critic_confident_while_a_blocking_challenge_is_open_is_a_gap():
    [gap] = confidence_gaps(0.5, 0.75, open_blocking=1)
    assert "Critic Confidence 0.75" in gap
    assert "1 open Blocking" in gap


def test_critic_just_below_the_threshold_is_not_a_gap():
    assert confidence_gaps(0.5, 0.74, open_blocking=3) == ()


def test_confident_critic_with_no_blocking_challenge_is_not_a_gap():
    assert confidence_gaps(0.9, 0.9, open_blocking=0) == ()


def test_proposer_confidence_needs_two_open_blocking_challenges_to_be_a_gap():
    assert confidence_gaps(0.9, 0.2, open_blocking=1) == ()
    [gap] = confidence_gaps(0.75, 0.2, open_blocking=2)
    assert "Proposer Confidence 0.75" in gap


def test_both_agents_can_contradict_the_ledger_in_one_round():
    gaps = confidence_gaps(0.8, 0.8, open_blocking=2)
    assert len(gaps) == 2
