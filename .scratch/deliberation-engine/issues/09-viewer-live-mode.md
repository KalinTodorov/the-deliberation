# 09: Live mode in the viewer

**What to build:** A presenter starts a Deliberation from the browser, choosing one of the three presets or typing a Feature Request, and watches the Rounds arrive as they happen, rendered exactly like a replay. When the run finishes it appears in the run picker straight away. Without an API key, live mode is clearly disabled with an explanation. A failed live call shows a clean error card rather than a stack trace.

**Blocked by:** 07

**Status:** done

- [x] Preset chips and a free-text request box start a run
- [x] Events stream into the same timeline rendering used for replays, with the view following new events
- [x] The finished run is immediately available to replay
- [x] Live mode is disabled, with an explanation, when the server reports no API key
- [x] Run failures show as an error card

**Notes:** `live.js` holds the launcher dialog and `followRun`, which wraps `EventSource`: it closes the source on `decision_ready` or `run_failed` (so the browser doesn't reconnect), and since the server replays every earlier event to a new subscriber, it skips the events already seen after a reconnect. If the server refuses the stream outright (EventSource closes), the run ends on a `run_failed` card saying so; a dropped connection is retried by the browser, and a restarted server replays the run, ending on its `interrupted` card. `app.js` opens a run by fetching its trace; a trace with no final event that isn't listed `interrupted` is still running, so the viewer follows its stream instead. That means reloading the page, or picking a running run, picks the live run up again. The view follows new events only while the presenter is on the latest step. A run too new to have a trace file gets a temporary "Live run" entry in the picker, labelled with its request; when it ends, the runs list is reloaded and it appears with its ending (a run that failed before its folder was written keeps the temporary entry). Each opened run is counted, so a slow trace load, or a stream from a run the presenter has left, never overwrites the run on screen. Preset chips fill the request box rather than starting at once, so the presenter sees the request first. Without an API key the dialog explains how to enable live runs and its controls are disabled. A refused start (503, 409, 422, 500) shows the server's reason in the dialog. No server change was needed. Browser-checked on 2026-12-02 against the scripted fake model, slowed to 1.5 s a call: a satisfied run, a run failing with a 402, no API key, a reload mid-run, and stepping back during a run.
