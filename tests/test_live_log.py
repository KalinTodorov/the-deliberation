"""The live event log behind the web stream (ticket 06): every subscriber,
however late, sees the run's whole event stream in order, then it ends."""

import threading

from deliberation.domain.events import (
    DecisionReady,
    DeliberationStarted,
    Event,
    RunFailed,
    SignalRejected,
)
from deliberation.infrastructure.live_log import LiveEventLog

STARTED = DeliberationStarted(request="r", models={}, round_ceiling=6)


def rejected(round_number: int) -> SignalRejected:
    return SignalRejected(round=round_number, reasons=["too early"])


def follow_in_background(log: LiveEventLog) -> tuple[threading.Thread, list[Event]]:
    seen: list[Event] = []
    follower = threading.Thread(target=lambda: seen.extend(log.follow()), daemon=True)
    follower.start()
    return follower, seen


def test_a_late_subscriber_gets_every_earlier_event_then_the_live_ones():
    log = LiveEventLog()
    log.emit(STARTED)
    log.emit(rejected(1))

    follower, seen = follow_in_background(log)
    log.emit(rejected(2))
    log.emit(DecisionReady(document={}))
    follower.join(timeout=5)

    assert not follower.is_alive(), "the stream did not close after the decision"
    assert [e.type for e in seen] == [
        "deliberation_started",
        "signal_rejected",
        "signal_rejected",
        "decision_ready",
    ]


def test_the_stream_closes_on_run_failed():
    log = LiveEventLog()
    follower, seen = follow_in_background(log)
    log.emit(STARTED)
    log.emit(RunFailed(error="402 Insufficient credits"))
    follower.join(timeout=5)

    assert not follower.is_alive(), "the stream did not close after the failure"
    assert [e.type for e in seen] == ["deliberation_started", "run_failed"]


def test_a_subscriber_after_the_end_gets_the_whole_run_and_returns():
    log = LiveEventLog()
    for event in (STARTED, rejected(1), DecisionReady(document={})):
        log.emit(event)

    assert [e.type for e in log.follow()] == [
        "deliberation_started",
        "signal_rejected",
        "decision_ready",
    ]
    assert log.finished
