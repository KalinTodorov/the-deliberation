# 07: Replay viewer: the debate timeline and presenter mode

**What to build:** A presenter opens the viewer, picks a saved run and steps through the Deliberation one event at a time while narrating. The Proposer's turns appear in a blue column and the Critic's in an amber column, grouped under Round dividers. Each card shows the message, the actions with their Ledger IDs, and the agent's Confidence. Rejected Satisfaction Signals and rule violations appear inline as highlighted system cards, and a termination banner explains why the Deliberation ended. The design reads well on a projector and loads nothing from the internet.

**Blocked by:** 06

**Status:** done

- [x] Run picker listing golden and local runs
- [x] Next/previous with the arrow keys and Space, jump to start/end, a progress indicator
- [x] Auto-play with speed control
- [x] Two coloured columns grouped by Round, with action lines that cite IDs
- [x] Inline cards for rejected signals and rule violations; a termination banner with its reason and explanation
- [x] Plain HTML/CSS/JS in a few small modules, no build step and no CDN; large type and high contrast

**Notes:** The viewer lives in `src/deliberation/interfaces/viewer/` and is served by `serve` at `/`, mounted after the API so `/api` routes always win. Three modules: `timeline.js` arranges events up to a step into Rounds (pure, so ticket 09's live mode can reuse it), `render.js` draws it as DOM (always as text, never HTML, so model output cannot inject markup), and `app.js` owns the picker, keys and auto-play. A rule violation is reported just before its turn, so it is drawn in the column of the agent whose turn it belongs to. Each action line quotes what the ID refers to, from that turn's Ledger snapshot. The run ID is kept in the URL hash. PageUp/PageDown also step, so a presentation clicker works. Confidence gaps from `round_scored` are shown inline too; the score itself sits on the Round divider (the chart is ticket 08). A failed run ends on an error card, and a trace that never ended (listed `interrupted`) gets the same `run_failed` the server's stream adds, so every replay has an ending; ticket 09 reuses the card for live failures. A dropped Challenge's action line points at its rule violation, since it never entered the Ledger. HTTP tests cover serving, the MIME types of the modules and that no file references the internet. The JS is checked in a browser, not by tests, as the SPEC asks for no JS tooling. Browser-checked on 2026-12-02 against real runs (satisfied, failed, with violations) and scripted ones (signal rejected, stalemate).
