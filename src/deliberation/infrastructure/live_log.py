"""The live event log: the third sink, which feeds the web stream (SPEC,
Event stream). It keeps every event of one run, so a subscriber that joins
late still sees the whole run, in order, from the first event."""

import asyncio
import threading
from collections.abc import AsyncIterator

from deliberation.domain.events import FINAL_EVENT_TYPES, Event


class LiveEventLog:
    """Thread-safe: the Deliberation emits from its own thread while
    subscribers follow it from the server's event loop."""

    def __init__(self) -> None:
        self._events: list[Event] = []
        self._lock = threading.Lock()

    def events(self) -> list[Event]:
        """Every event so far."""
        with self._lock:
            return list(self._events)

    @property
    def finished(self) -> bool:
        with self._lock:
            return bool(self._events) and self._events[-1].type in FINAL_EVENT_TYPES

    def emit(self, event: Event) -> None:
        with self._lock:
            self._events.append(event)

    async def follow(self, poll_seconds: float = 0.1) -> AsyncIterator[Event]:
        """Every event so far, then each new one as it arrives; ends after
        the decision or the failure. Waiting is a sleep on the event loop,
        so a subscriber that goes away is simply cancelled and holds no
        thread."""
        position = 0
        while True:
            with self._lock:
                new = self._events[position:]
            for event in new:
                yield event
                if event.type in FINAL_EVENT_TYPES:
                    return
            position += len(new)
            if not new:
                await asyncio.sleep(poll_seconds)
