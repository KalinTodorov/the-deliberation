# 04: Compact turns and Ledger selection

**What to build:** The presenter can scan a whole debate in a screen or two and follow one **Ledger** item through it. Turn cards are collapsed to a header line, a two-line message and one line per action. Clicking a **Ledger** ID, on an action in the debate or on a row of the **Ledger** panel, selects it: every action and row with that ID expands and is highlighted, and the **Ledger** panel scrolls to it. See the spec: `.scratch/eval-and-compact-viewer/SPEC.md`.

**Blocked by:** 03 (Viewer shows current state only)

**Status:** done

- [x] A turn card's header shows the role, Round and **Confidence** as text; the confidence bar is gone and the role colours stay
- [x] A turn's message is cut to two lines; clicking it shows the full message and the **Confidence** reason, and clicking again collapses it
- [x] Each action is one line (verb, ID, severity, target, text cut with an ellipsis)
- [x] **Ledger** rows are one line until selected
- [x] Clicking an action or a **Ledger** row selects its ID: every action and row with it expands and is highlighted, and the **Ledger** panel scrolls to the row
- [x] Only one ID is selected at a time; clicking the selected ID again clears the selection
- [x] Expanding a turn's message is separate from selecting an ID
- [x] In a live run, new events do not clear the selection or jump the view
- [x] Selection and expansion work from the keyboard (focusable, Enter or Space)
- [x] Model and agent text is still set as text, never as HTML
- [x] The Decision Document tab is unchanged
- [x] The README's viewer section describes the compact cards and selection
- [x] Checked by hand in a browser on a golden run and on a live run

**Notes:** Selection and expansion are two pieces of viewer state in `app.js`: the selected Ledger ID (or none) and the set of expanded turns, keyed by the index of their `turn_completed` event, which a live run never changes. Rendering tags every action and Ledger row with `data-ledger-id`; one function, `applyView`, toggles the `selected` and `expanded` classes and the ARIA states after every render and every click, so a click changes classes only, while a new live event redraws and reapplies both. A redraw keeps the keyboard focus on the same button. Messages, actions and Ledger rows are real `<button>`s, so Enter and Space work with no key handling of their own, and clicks reach two delegated listeners. While an ID is selected, a live run does not scroll to the newest turn; clearing it resumes following. The grids holding cards, actions and Ledger rows now use `minmax(0, 1fr)`, so one-line text is cut with an ellipsis instead of widening the card. Browser-checked on 2026-12-03 in Chrome against a golden run (compact cards; header shows Round and Confidence; C1 selected from an action expands and highlights its three actions and its Ledger row and scrolls the panel; a Ledger row click selects; clicking the selected ID again clears it; message expand/collapse shows the Confidence reason and leaves the selection alone; Enter on an action and Space on a message work; no console errors) and against live runs on a scratch server with the scripted fake LLM slowed to 2.5 s a call (the selection survived every new turn and the scroll position stayed at 0 while the debate grew). The README screenshot `docs/images/viewer-golden-run.png` still shows the old tall cards; it can be retaken with ticket 05's documentation pass.
