# 08: Viewer side panels

**What to build:** While stepping through a run, the presenter can show the state behind the debate. A Ledger panel shows every item and Challenge with status chips that change as Rounds advance. A chart plots the Disagreement Score Round by Round, with both agents' Confidence overlaid. A Decision Document tab renders the final document. A collapsible panel shows tokens, latency and cost per turn and in total.

**Blocked by:** 07

**Status:** done

- [x] The Ledger panel always reflects the latest snapshot at the current step, grouped by kind, with status chips
- [x] The chart fills in Round by Round; drawn as hand-written SVG with no chart library
- [x] The Decision Document tab renders every section, including Open Questions with origin, severity and deciding role
- [x] The stats panel shows each turn's model, tokens, latency and cost, plus run totals

**Notes:** Two more modules: `panels.js` (a pure `buildPanels(events, step)` like `buildTimeline`, plus DOM for the Ledger, stats and Decision Document) and `chart.js` (hand-drawn SVG). The panels sit beside the debate (below it on narrow screens), and `L` hides them for a full-width debate. The Ledger shows the snapshot of the latest turn at or before the step, and highlights the IDs the current turn touched. At the termination step it applies what the engine does to Challenges still open (a satisfied run escalates the open Minor ones, any other ending marks them contested), so the panel agrees with the Decision Document. The chart's x axis runs to the Round Ceiling and its score axis to the run's highest score, so it fills in without rescaling. The Decision Document tab waits for the `decision_ready` step and offers a jump to the end; a run that failed says it has none. The stats table sums the turns so far, and once the document exists it adds the whole run's figures (with the Summarizer, wall-clock time). The no-internet test now allows the SVG namespace name, which is never fetched. Browser-checked on 2026-12-02 against a real 4-Round satisfied run (totals match `decision.md`) and a scripted Stalemate with contested Open Questions.
