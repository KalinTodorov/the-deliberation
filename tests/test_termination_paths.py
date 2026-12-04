"""Every way a Deliberation can end, each through its own script over the
LLM port (ticket 03, SPEC Testing Decisions)."""

from dataclasses import replace

import pytest

from deliberation.application.config import EngineConfig
from deliberation.application.ports import InvalidOutputError, LlmError
from deliberation.application.service import DeliberationError
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import SignalRejected, Terminated
from fakes import RecordingSink, ScriptedLlm, run_scripted
from scripts import (
    CEILING_OF_3,
    INVALID_ONCE_THEN_RECOVERS,
    INVALID_TWICE,
    SATISFIED_IN_ROUND_2,
    SIGNAL_REJECTED_IN_ROUND_1,
    SIGNAL_REJECTED_WHILE_ASKING,
    SIGNAL_REJECTED_WHILE_BLOCKING_OPEN,
    STALEMATE,
)

ROUND = ["turn_completed", "turn_completed", "round_scored"]
ENDING = ["terminated", "decision_ready"]


def run(
    script, config: EngineConfig | None = None
) -> tuple[DecisionDocument, RecordingSink, ScriptedLlm]:
    sink = RecordingSink()
    document, llm = run_scripted(script, sink, config=config)
    return document, sink, llm


def rejections(sink: RecordingSink) -> list[SignalRejected]:
    return [e for e in sink.events if isinstance(e, SignalRejected)]


def open_questions(document: DecisionDocument) -> list[tuple[str, str, bool]]:
    return [(q.challenge_id, q.severity, q.contested) for q in document.open_questions]


# -- Satisfaction Signal --------------------------------------------------------


def test_a_signal_given_with_a_new_challenge_is_rejected_until_the_proposer_answers_it():
    document, sink, _ = run(SIGNAL_REJECTED_WHILE_ASKING)

    [rejection] = rejections(sink)
    assert rejection.round == 2
    assert rejection.reasons == [
        "New Challenges raised in the same turn still need the Proposer's answer: C2"
    ]
    assert (document.termination_reason, document.rounds) == ("satisfied", 3)
    assert open_questions(document) == []


def test_a_signal_in_round_1_is_rejected_and_the_deliberation_continues():
    document, sink, _ = run(SIGNAL_REJECTED_IN_ROUND_1)

    assert sink.types == [
        "deliberation_started",
        "turn_completed",
        "turn_completed",
        "signal_rejected",
        "round_scored",
        *ROUND,
        *ENDING,
    ]
    [rejection] = rejections(sink)
    assert rejection.round == 1
    assert rejection.reasons == [
        "Round 1 is before the minimum Round 2",
        "New Challenges raised in the same turn still need the Proposer's answer: C1",
    ]
    assert (document.termination_reason, document.rounds) == ("satisfied", 2)


def test_a_signal_with_blocking_challenges_open_is_rejected_naming_them():
    document, sink, _ = run(SIGNAL_REJECTED_WHILE_BLOCKING_OPEN)

    assert sink.types == [
        "deliberation_started",
        *ROUND,
        "turn_completed",
        "turn_completed",
        "signal_rejected",
        "round_scored",
        *ROUND,
        *ENDING,
    ]
    [rejection] = rejections(sink)
    assert rejection.round == 2
    assert rejection.reasons == ["Blocking Challenges still open: C1, C2"]
    # The Deliberation went on, and the signal in Round 3 was valid.
    assert (document.termination_reason, document.rounds) == ("satisfied", 3)
    assert document.open_questions == []
    assert [(p.score, p.delta) for p in document.trajectory] == [(4, None), (4, 0), (0, -4)]
    assert {a.id: a.fate for a in document.assumptions} == {"A1": "revised"}


def test_a_valid_signal_escalates_the_minor_challenges_still_open():
    document, sink, _ = run(SATISFIED_IN_ROUND_2)

    assert rejections(sink) == []
    assert document.termination_reason == "satisfied"
    assert "Minor Challenge C2 is escalated" in document.termination_explanation
    # C2 was minor and maintained: escalated to humans, not contested.
    assert open_questions(document) == [("C2", "minor", False)]


def challenge_statuses(sink: RecordingSink) -> dict[str, str]:
    """The Challenge statuses in the Ledger the terminated event carries."""
    [terminated] = [e for e in sink.events if isinstance(e, Terminated)]
    return {c["id"]: c["status"] for c in terminated.ledger["challenges"].values()}


def test_the_terminated_event_carries_the_ledger_with_minor_challenges_escalated():
    _, sink, _ = run(SATISFIED_IN_ROUND_2)

    # A viewer shows the closed Ledger without re-implementing the rule.
    assert challenge_statuses(sink) == {"C1": "resolved", "C2": "escalated", "C3": "resolved"}


def test_the_terminated_event_carries_the_ledger_with_open_challenges_contested():
    _, sink, _ = run(STALEMATE)

    assert challenge_statuses(sink) == {"C1": "contested", "C2": "contested"}


# -- Stalemate and the Round Ceiling --------------------------------------------


def test_two_quiet_rounds_end_in_a_stalemate_with_contested_open_questions():
    document, sink, _ = run(STALEMATE)

    assert sink.types == ["deliberation_started", *ROUND, *ROUND, *ROUND, *ENDING]
    assert (document.termination_reason, document.rounds) == ("stalemate", 3)
    assert "2 consecutive Rounds" in document.termination_explanation
    # Every open Challenge is Contested, blocking first.
    assert open_questions(document) == [("C1", "blocking", True), ("C2", "minor", True)]
    c1 = document.open_questions[0]
    assert c1.proposer_position == "HR tells us within a week of any departure."
    assert c1.critic_position == "What happens when the contact leaves?"
    assert {a.id: a.fate for a in document.assumptions} == {"A1": "contested"}
    assert [(p.score, p.delta) for p in document.trajectory] == [(3, None), (3, 0), (3, 0)]


def test_the_round_ceiling_ends_the_deliberation_with_open_challenges_contested():
    config = EngineConfig(termination=replace(EngineConfig().termination, round_ceiling=3))
    document, sink, llm = run(CEILING_OF_3, config)

    assert sink.types == ["deliberation_started", *ROUND, *ROUND, *ROUND, *ENDING]
    started = sink.events[0]
    assert started.type == "deliberation_started"
    assert started.round_ceiling == 3
    assert (document.termination_reason, document.rounds) == ("ceiling", 3)
    assert "Round Ceiling of 3" in document.termination_explanation
    assert open_questions(document) == [("C1", "blocking", True)]
    assert {a.id: a.fate for a in document.assumptions} == {"A1": "contested"}
    assert [(p.score, p.delta) for p in document.trajectory] == [(2, None), (2, 0), (2, 0)]
    assert len(llm.calls) == 7  # three Rounds and the Summarizer, nothing more


# -- Invalid agent output -------------------------------------------------------


def test_invalid_output_is_retried_once_with_the_validation_error_and_recovers():
    document, sink, llm = run(INVALID_ONCE_THEN_RECOVERS)

    assert "run_failed" not in sink.types
    assert document.termination_reason == "satisfied"
    first_try, retry = llm.calls[1], llm.calls[2]
    assert retry.briefing.startswith(first_try.briefing)
    retry_note = retry.briefing.removeprefix(first_try.briefing)
    assert "I forgot my Confidence." in retry_note  # the invalid arguments
    assert "confidence" in retry_note  # the field the validation error names
    assert "Field required" in retry_note  # and the error itself


def test_a_reply_without_a_usable_tool_call_is_retried_once_and_recovers():
    no_tool_call = InvalidOutputError("critic did not call the tool CriticTurn")
    script = [SATISFIED_IN_ROUND_2[0], no_tool_call, *SATISFIED_IN_ROUND_2[1:]]
    document, sink, llm = run(script)

    assert "run_failed" not in sink.types
    assert document.termination_reason == "satisfied"
    first_try, retry = llm.calls[1], llm.calls[2]
    assert "did not call the tool CriticTurn" in retry.briefing.removeprefix(first_try.briefing)


# A turn that puts its actions only in the message, as DeepSeek sometimes does.
EMPTY_PROPOSER_TURN = {
    "message": "I revise S1, defend A2 and concede A1.",
    "confidence": {"score": 0.6, "reason": "r"},
}


def test_a_proposer_turn_that_answers_no_open_challenge_is_asked_again():
    script = [*SATISFIED_IN_ROUND_2[:2], EMPTY_PROPOSER_TURN, *SATISFIED_IN_ROUND_2[2:]]
    document, sink, llm = run(script)

    assert "run_failed" not in sink.types
    assert document.termination_reason == "satisfied"
    first_try, retry = llm.calls[2], llm.calls[3]
    retry_note = retry.briefing.removeprefix(first_try.briefing)
    assert "C1, C2, C3" in retry_note  # the Challenges it still owes an answer


def test_the_re_ask_quotes_the_turns_own_message_so_its_decisions_are_recorded():
    script = [*SATISFIED_IN_ROUND_2[:2], EMPTY_PROPOSER_TURN, *SATISFIED_IN_ROUND_2[2:]]
    _, _, llm = run(script)

    first_try, retry = llm.calls[2], llm.calls[3]
    retry_note = retry.briefing.removeprefix(first_try.briefing)
    assert "I revise S1, defend A2 and concede A1." in retry_note
    assert "only the tool fields reach the Ledger" in retry_note


def test_an_opening_proposal_over_the_item_limit_is_asked_again():
    opening = SATISFIED_IN_ROUND_2[0]
    crowded = {**opening, "new_items": opening["new_items"] * 2}  # 12 items, limit 10
    document, _, llm = run([crowded, *SATISFIED_IN_ROUND_2])

    assert document.termination_reason == "satisfied"
    first_try, retry = llm.calls[0], llm.calls[1]
    assert "It proposed 12 items" in retry.briefing.removeprefix(first_try.briefing)


def test_a_revision_over_the_word_limit_is_asked_again_and_then_accepted():
    # Round 2 Proposer: its C1 revision rewritten at 70 words, twice.
    long_text = " ".join(["word"] * 70)
    answer = SATISFIED_IN_ROUND_2[2]
    responses = [
        {**r, "replacement": long_text} if r.get("replacement") else r for r in answer["responses"]
    ]
    rambling = {**answer, "responses": responses}
    script = [*SATISFIED_IN_ROUND_2[:2], rambling, rambling, *SATISFIED_IN_ROUND_2[3:]]
    document, sink, llm = run(script)

    assert "run_failed" not in sink.types
    retry_note = llm.calls[3].briefing.removeprefix(llm.calls[2].briefing)
    assert "Items over 60 words (revision for C1)" in retry_note
    [s1] = [e for e in document.scope_in if e.id == "S1"]
    assert s1.text == long_text  # accepted as it is after the one re-ask


def test_a_re_ask_for_length_that_comes_back_empty_keeps_the_original_turn():
    # The first answer records its actions but one revision runs long; the
    # retry drops every action. The usable first answer must stand.
    long_text = " ".join(["word"] * 70)
    answer = SATISFIED_IN_ROUND_2[2]
    responses = [
        {**r, "replacement": long_text} if r.get("replacement") else r for r in answer["responses"]
    ]
    script = [
        *SATISFIED_IN_ROUND_2[:2],
        {**answer, "responses": responses},
        EMPTY_PROPOSER_TURN,
        *SATISFIED_IN_ROUND_2[3:],
    ]
    document, sink, _ = run(script)

    assert not [e for e in sink.events if e.type == "rule_violation"]
    [s1] = [e for e in document.scope_in if e.id == "S1"]
    assert s1.text == long_text


def test_an_opening_proposal_with_no_items_is_asked_again():
    document, _, llm = run([EMPTY_PROPOSER_TURN, *SATISFIED_IN_ROUND_2])

    assert document.termination_reason == "satisfied"
    first_try, retry = llm.calls[0], llm.calls[1]
    assert "new_items" in retry.briefing.removeprefix(first_try.briefing)


def test_a_critic_turn_with_no_verdict_on_open_challenges_is_asked_again():
    empty_critic = {"message": "C1 is settled.", "confidence": {"score": 0.5, "reason": "r"}}
    script = [*SATISFIED_IN_ROUND_2[:3], empty_critic, *SATISFIED_IN_ROUND_2[3:]]
    document, _, llm = run(script)

    assert document.termination_reason == "satisfied"
    first_try, retry = llm.calls[3], llm.calls[4]
    assert "C1, C2, C3" in retry.briefing.removeprefix(first_try.briefing)


def test_an_opening_review_that_raises_no_challenge_is_asked_again():
    empty_review = {"message": "S1 is undefined.", "confidence": {"score": 0.5, "reason": "r"}}
    script = [SATISFIED_IN_ROUND_2[0], empty_review, *SATISFIED_IN_ROUND_2[1:]]
    document, _, llm = run(script)

    assert document.termination_reason == "satisfied"
    first_try, retry = llm.calls[1], llm.calls[2]
    assert "new_challenges" in retry.briefing.removeprefix(first_try.briefing)


def test_a_turn_still_missing_its_actions_after_two_re_asks_is_accepted():
    script = [
        *SATISFIED_IN_ROUND_2[:2],
        EMPTY_PROPOSER_TURN,
        EMPTY_PROPOSER_TURN,
        EMPTY_PROPOSER_TURN,
        *SATISFIED_IN_ROUND_2[3:],
    ]
    _, sink, _ = run(script)

    assert "run_failed" not in sink.types
    unanswered = [e for e in sink.events if e.type == "rule_violation"]
    assert {e.kind for e in unanswered} == {"unanswered_challenge"}


def test_an_invalid_retry_after_a_turn_missing_its_actions_keeps_that_turn():
    # The first turn was usable, so a broken re-ask must not abort the run.
    no_tool_call = InvalidOutputError("proposer did not call the tool ProposerTurn")
    script = [*SATISFIED_IN_ROUND_2[:2], EMPTY_PROPOSER_TURN, no_tool_call]
    script += SATISFIED_IN_ROUND_2[3:]
    _, sink, _ = run(script)

    assert "run_failed" not in sink.types
    unanswered = [e for e in sink.events if e.type == "rule_violation"]
    assert {e.kind for e in unanswered} == {"unanswered_challenge"}


def test_a_failed_model_call_emits_run_failed_and_aborts_cleanly():
    refused = LlmError("OpenRouter refused the call: 402 Insufficient credits")
    sink = RecordingSink()
    with pytest.raises(DeliberationError, match="Insufficient credits"):
        run_scripted([SATISFIED_IN_ROUND_2[0], refused], sink)

    assert sink.types == ["deliberation_started", "turn_completed", "run_failed"]


def test_invalid_output_twice_emits_run_failed_and_aborts_cleanly():
    sink = RecordingSink()
    with pytest.raises(DeliberationError, match="critic produced invalid output twice"):
        run_scripted(INVALID_TWICE, sink)

    assert sink.types == ["deliberation_started", "turn_completed", "run_failed"]
    failed = sink.events[-1]
    assert failed.type == "run_failed"
    assert "critic" in failed.error


def test_summarizer_invalid_twice_emits_run_failed_and_writes_no_decision():
    script = [*SIGNAL_REJECTED_IN_ROUND_1[:-1], {}, {}]
    sink = RecordingSink()
    with pytest.raises(DeliberationError, match="summarizer"):
        run_scripted(script, sink)

    assert sink.types[-2:] == ["terminated", "run_failed"]
    assert "decision_ready" not in sink.types


def test_an_unexpected_error_still_ends_the_event_stream_with_run_failed():
    # A live stream waits for run_failed or decision_ready, so a bug must not
    # leave it hanging: the event goes out, then the error propagates as-is.
    sink = RecordingSink()
    with pytest.raises(RuntimeError, match="disk full"):
        run_scripted([SATISFIED_IN_ROUND_2[0], RuntimeError("disk full")], sink)

    assert sink.types == ["deliberation_started", "turn_completed", "run_failed"]
    assert "disk full" in sink.events[-1].error
