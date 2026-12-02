# 08: Viewer side panels

**What to build:** While stepping through a run, the presenter can show the state behind the debate. A Ledger panel shows every item and Challenge with status chips that change as Rounds advance. A chart plots the Disagreement Score Round by Round, with both agents' Confidence overlaid. A Decision Document tab renders the final document. A collapsible panel shows tokens, latency and cost per turn and in total.

**Blocked by:** 07

**Status:** done

- [x] The Ledger panel always reflects the latest snapshot at the current step, grouped by kind, with status chips
- [x] The chart fills in Round by Round; drawn as hand-written SVG with no chart library
- [x] The Decision Document tab renders every section, including Open Questions with origin, severity and deciding role
- [x] The stats panel shows each turn's model, tokens, latency and cost, plus run totals

**Notes:** The pure `buildPanels(events, step)` sits beside `buildTimeline` in `timeline.js`; two new modules draw it: `panels.js` (the Ledger, stats and Decision Document as DOM) and `chart.js` (hand-drawn SVG). The SPEC's "three small modules" now reads "a few". The panels sit beside the debate (below it on narrow screens), and `L` hides them for a full-width debate; `D` switches to the Decision Document tab. The Ledger shows the snapshot of the latest turn at or before the step and highlights every entry that differs from the snapshot before, so a revised or withdrawn item lights up, not the Challenge its action names. The `terminated` event now carries the Ledger after open Challenges are closed (escalated on a satisfied run, contested otherwise), so the panel agrees with the Decision Document without the viewer re-implementing that rule; a trace written before that keeps the last turn's snapshot. In a replay the chart's score axis is sized to the run's highest score and the x axis runs to the Round Ceiling, so it fills in without rescaling; a live run's score axis grows only if a score outgrows it. The Decision Document tab waits for the `decision_ready` step and offers a jump to the latest step; a failed run says it has none. The stats table sums the turns so far, and once the document exists it adds the whole run's figures (with the Summarizer, wall-clock time). The no-internet test now allows the SVG namespace name, which is never fetched. Browser-checked on 2026-12-02 against a real 4-Round satisfied run (totals match `decision.md`) and a scripted Stalemate with contested Open Questions.
