# 06: Demo server API and live event stream

**What to build:** A presenter runs `serve` and gets a local HTTP API that the viewer can build on. It provides:
- live-run availability (whether an API key is present) and the configured models;
- the shipped presets;
- a list of golden and local runs with their Termination Reason and number of Rounds;
- any run's full trace;
- a way to start a new run in the background;
- a live server-sent event stream that replays earlier events to late subscribers and closes on the decision or on failure.

The same event stream feeds the trace file, so live and replay are always the same data.

**Blocked by:** 04

**Status:** done

- [x] Endpoints for status, presets, the runs list, a run's trace, starting a run, and the live stream
- [x] A late subscriber receives every earlier event, then the live ones
- [x] The stream closes after the decision or run-failed event
- [x] Malformed run IDs are rejected, so they can't be used for path traversal
- [x] HTTP tests run with the scripted fake model injected, with no network access
- [x] Without an API key the server still starts, reports live runs as unavailable, and serves replays

**Notes:** The service now ends every run's event stream on `run_failed`, even for an unexpected error, so a live stream can never hang. A viewer using `EventSource` must close it on `decision_ready` or `run_failed`, or the browser reconnects (ticket 09). Live runs are kept in memory for the server's lifetime; after a restart the same run streams from its trace file, and a run the restart cut off is listed as `interrupted` and its stream ends on a `run_failed` saying so. The live stream waits on the event loop, not a thread, so a closed browser tab costs nothing. Smoke-tested against the real `runs/` folder: status, presets, the runs list, trace and a replayed stream (2026-12-02).
