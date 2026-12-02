"""The live event log behind the web stream (ticket 06): every subscriber,
however late, sees the run's whole event stream in order, then it ends."""

import asyncio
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


def follow(log: LiveEventLog) -> list[Event]:
    async def collect() -> list[Event]:
        return [event async for event in log.follow(poll_seconds=0.01)]

    return asyncio.run(asyncio.wait_for(collect(), timeout=5))


def emit_later(log: LiveEventLog, *events: Event) -> threading.Thread:
    """Emit from another thread, as the Deliberation does, once the
    subscriber is already waiting."""

    def emit() -> None:
        threading.Event().wait(0.05)
        for event in events:
            log.emit(event)

    emitter = threading.Thread(target=emit, daemon=True)
    emitter.start()
    return emitter


def test_a_late_subscriber_gets_every_earlier_event_then_the_live_ones():
    log = LiveEventLog()
    log.emit(STARTED)
    log.emit(rejected(1))
    emit_later(log, rejected(2), DecisionReady(document={}))

    assert [e.type for e in follow(log)] == [
        "deliberation_started",
        "signal_rejected",
        "signal_rejected",
        "decision_ready",
    ]


def test_the_stream_closes_on_run_failed():
    log = LiveEventLog()
    emit_later(log, STARTED, RunFailed(error="402 Insufficient credits"))

    assert [e.type for e in follow(log)] == ["deliberation_started", "run_failed"]


def test_a_subscriber_after_the_end_gets_the_whole_run_and_returns():
    log = LiveEventLog()
    for event in (STARTED, rejected(1), DecisionReady(document={})):
        log.emit(event)

    assert [e.type for e in follow(log)] == [
        "deliberation_started",
        "signal_rejected",
        "decision_ready",
    ]
    assert log.finished
