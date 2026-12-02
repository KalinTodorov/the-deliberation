# 09: Live mode in the viewer

**What to build:** A presenter starts a Deliberation from the browser, choosing one of the three presets or typing a Feature Request, and watches the Rounds arrive as they happen, rendered exactly like a replay. When the run finishes it appears in the run picker straight away. Without an API key, live mode is clearly disabled with an explanation. A failed live call shows a clean error card rather than a stack trace.

**Blocked by:** 07

**Status:** ready-for-agent

- [ ] Preset chips and a free-text request box start a run
- [ ] Events stream into the same timeline rendering used for replays, with the view following new events
- [ ] The finished run is immediately available to replay
- [ ] Live mode is disabled, with an explanation, when the server reports no API key
- [ ] Run failures show as an error card
