# 08: Viewer side panels

**What to build:** While stepping through a run, the presenter can show the state behind the debate. A Ledger panel shows every item and Challenge with status chips that change as Rounds advance. A chart plots the Disagreement Score Round by Round, with both agents' Confidence overlaid. A Decision Document tab renders the final document. A collapsible panel shows tokens, latency and cost per turn and in total.

**Blocked by:** 07

**Status:** ready-for-agent

- [ ] The Ledger panel always reflects the latest snapshot at the current step, grouped by kind, with status chips
- [ ] The chart fills in Round by Round; drawn as hand-written SVG with no chart library
- [ ] The Decision Document tab renders every section, including Open Questions with origin, severity and deciding role
- [ ] The stats panel shows each turn's model, tokens, latency and cost, plus run totals
