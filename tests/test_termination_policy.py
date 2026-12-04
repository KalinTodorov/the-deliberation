"""The termination policy at the domain seam: Satisfaction Signal validation
and the order of the three endings (SPEC, Round and termination)."""

import pytest

from deliberation.domain.termination import (
    TerminationConfig,
    decide_termination,
    validate_signal,
)

DEFAULTS = TerminationConfig()  # minimum Round 2, two quiet Rounds, ceiling 6


def test_signal_from_the_minimum_round_with_no_blocking_open_is_valid():
    assert validate_signal(2, [], DEFAULTS) is None


def test_signal_before_the_minimum_round_is_rejected_with_the_reason():
    rejection = validate_signal(1, [], DEFAULTS)
    assert rejection is not None
    assert rejection.reasons == ("Round 1 is before the minimum Round 2",)


def test_signal_with_blocking_open_is_rejected_naming_every_open_blocking_challenge():
    rejection = validate_signal(4, ["C1", "C4"], DEFAULTS)
    assert rejection is not None
    assert rejection.reasons == ("Blocking Challenges still open: C1, C4",)


def test_a_signal_can_be_rejected_for_both_reasons_at_once():
    rejection = validate_signal(1, ["C2"], DEFAULTS)
    assert rejection is not None
    assert len(rejection.reasons) == 2


def test_signal_given_while_raising_new_challenges_is_rejected_naming_them():
    rejection = validate_signal(3, [], DEFAULTS, ["C7", "C8"])
    assert rejection is not None
    assert rejection.reasons == (
        "New Challenges raised in the same turn still need the Proposer's answer: C7, C8",
    )


def test_minimum_round_is_configurable():
    assert validate_signal(2, [], TerminationConfig(min_round=3)) is not None
    assert validate_signal(3, [], TerminationConfig(min_round=3)) is None


def decide(
    round_number: int,
    *,
    signal_valid: bool = False,
    quiet_streak: int = 0,
    open_challenges: tuple[str, ...] = (),
    config: TerminationConfig = DEFAULTS,
):
    return decide_termination(
        round_number=round_number,
        signal_valid=signal_valid,
        quiet_streak=quiet_streak,
        open_challenge_ids=open_challenges,
        config=config,
    )


def test_the_deliberation_continues_when_no_ending_applies():
    assert decide(3, quiet_streak=1) is None


def test_a_valid_signal_ends_the_deliberation_as_satisfied():
    ending = decide(2, signal_valid=True)
    assert ending is not None
    assert ending.reason == "satisfied"
    assert "Round 2" in ending.explanation


def test_a_satisfied_ending_names_the_minor_challenges_it_escalates():
    ending = decide(3, signal_valid=True, open_challenges=("C4", "C6"))
    assert ending is not None
    assert "C4, C6" in ending.explanation
    assert "escalated" in ending.explanation


def test_a_satisfied_ending_with_nothing_open_claims_no_escalation():
    ending = decide(2, signal_valid=True)
    assert ending is not None
    assert "escalated" not in ending.explanation
    assert "no Challenge left open" in ending.explanation


@pytest.mark.parametrize("quiet_streak, round_number", [(2, 3), (0, 6)])
def test_an_unsettled_ending_names_the_challenges_left_contested(
    quiet_streak: int, round_number: int
):
    ending = decide(round_number, quiet_streak=quiet_streak, open_challenges=("C2",))
    assert ending is not None
    assert "C2" in ending.explanation
    assert "Contested" in ending.explanation


@pytest.mark.parametrize("quiet_streak, round_number", [(2, 3), (0, 6)])
def test_an_unsettled_ending_with_nothing_open_claims_no_contested_question(
    quiet_streak: int, round_number: int
):
    ending = decide(round_number, quiet_streak=quiet_streak)
    assert ending is not None
    assert "Contested" not in ending.explanation
    assert "no Challenge left open" in ending.explanation


def test_two_quiet_rounds_end_the_deliberation_as_a_stalemate():
    ending = decide(3, quiet_streak=2)
    assert ending is not None
    assert ending.reason == "stalemate"


def test_the_round_ceiling_ends_the_deliberation():
    ending = decide(6)
    assert ending is not None
    assert ending.reason == "ceiling"
    assert "6" in ending.explanation


def test_satisfied_wins_over_stalemate_and_ceiling():
    ending = decide(6, signal_valid=True, quiet_streak=2)
    assert ending is not None
    assert ending.reason == "satisfied"


def test_stalemate_wins_over_the_ceiling():
    ending = decide(6, quiet_streak=2)
    assert ending is not None
    assert ending.reason == "stalemate"


def test_stalemate_sensitivity_is_configurable():
    assert decide(4, quiet_streak=2, config=TerminationConfig(quiet_rounds=3)) is None


@pytest.mark.parametrize(
    "settings",
    [
        {"min_round": 0},
        {"quiet_rounds": 0},
        {"round_ceiling": 1, "min_round": 2},  # a valid signal could never happen
    ],
)
def test_a_policy_that_cannot_work_is_refused(settings: dict[str, int]):
    with pytest.raises(ValueError):
        TerminationConfig(**settings)
