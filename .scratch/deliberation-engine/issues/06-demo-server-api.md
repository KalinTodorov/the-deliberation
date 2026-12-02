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

**Status:** ready-for-agent

- [ ] Endpoints for status, presets, the runs list, a run's trace, starting a run, and the live stream
- [ ] A late subscriber receives every earlier event, then the live ones
- [ ] The stream closes after the decision or run-failed event
- [ ] Malformed run IDs are rejected, so they can't be used for path traversal
- [ ] HTTP tests run with the scripted fake model injected, with no network access
- [ ] Without an API key the server still starts, reports live runs as unavailable, and serves replays
