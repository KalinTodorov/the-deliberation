# 03: Viewer shows current state only

**What to build:** The presenter picks a run and sees its current state at once, with no playback bar. A replay opens on the finished debate, the full Disagreement Score chart and the final **Ledger**. A live run fills in as events arrive and keeps the newest turn in view, with the "is writing" placeholder still showing who it waits on. See the spec: `.scratch/eval-and-compact-viewer/SPEC.md`.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] The footer is gone: no step buttons, scrubber, progress counter, Play or Speed
- [x] A replay shows every event of the run as soon as it is picked: the whole debate, the full chart, the final **Ledger** and stats
- [x] A live run renders each event as it arrives and scrolls the newest turn into view; the "is writing" placeholder still appears
- [x] The Live badge is in the header
- [x] D, L and N still work; the stepping and auto-play shortcuts are removed, and the shortcut hint lists only the keys that remain
- [x] Code used only for stepping and auto-play is removed, not left unused
- [x] Model and agent text is still set as text, never as HTML
- [x] The README's viewer section describes the current-state view instead of stepping
- [x] Checked by hand in a browser on a golden run and on a live run; the existing server tests pass

**Notes:** The view models (`buildTimeline`, `buildPanels`) now take every event received so far — the `step` parameter, the per-entry event indexes and the current-step highlight are gone, and `renderTimeline` returns the element to keep in view (the writing placeholder, else the latest entry). A replay renders once and opens at the top of the debate; a live run re-renders on every event and scrolls the newest turn into view, always following (there is no step to fall behind). The quiet-period rule for the "is writing" placeholder is unchanged. The Ledger's changed-row highlight now marks what the latest event changed, which is what a live run just did and, for a replay, what the ending closed. The Decision Document tab's empty state lost its "Jump to the latest step" button; the tab itself is unchanged. The Live badge and the shortcut hint (D document · L panels · N live run) moved into the header. The two README screenshots were regenerated from the new view. Browser-checked on 2026-12-02 by driving headless Chrome over the DevTools protocol: 21 checks passed — a golden run (no footer or playback controls, all 4 turns, banner, full 5 → 0 chart and final Ledger at once, D/L/N work, ArrowRight/Space/P/Home/End do nothing) and a live run on a scratch server with the scripted fake LLM slowed to 2.5 s a call (Live badge in the header, "Proposer is writing" then "Critic is writing", newest turn kept in view, finished state with the run in the picker). All 164 existing tests, ruff, mypy and the import contracts pass.
