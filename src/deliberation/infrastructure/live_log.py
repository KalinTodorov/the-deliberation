"""The live event log: the third sink, which feeds the web stream (SPEC,
Event stream). It keeps every event of one run, so a subscriber that joins
late still sees the whole run, in order, from the first event."""

import threading
from collections.abc import Iterator

from deliberation.domain.events import Event

FINAL_EVENTS = ("decision_ready", "run_failed")


class LiveEventLog:
    """Thread-safe: the Deliberation emits from its own thread while any
    number of subscribers follow it from others."""

    def __init__(self) -> None:
        self._events: list[Event] = []
        self._changed = threading.Condition()

    @property
    def finished(self) -> bool:
        with self._changed:
            return bool(self._events) and self._events[-1].type in FINAL_EVENTS

    def emit(self, event: Event) -> None:
        with self._changed:
            self._events.append(event)
            self._changed.notify_all()

    def follow(self) -> Iterator[Event]:
        """Every event so far, then each new one as it arrives; ends after
        the decision or the failure."""
        position = 0
        while True:
            with self._changed:
                while len(self._events) <= position:
                    self._changed.wait()
                event = self._events[position]
            position += 1
            yield event
            if event.type in FINAL_EVENTS:
                return
