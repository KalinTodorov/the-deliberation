# 12: `DECISIONS.md` and the architecture document

**What to build:** A reviewer can understand why the system is built the way it is. DECISIONS (500–1000 words) covers:
- how the prompts were designed, using real evidence from the tuning log;
- how termination works, and the alternatives considered (a plain round counter, judge-decides termination, a convergence-only rule);
- the Ledger, the different model families, OpenRouter, and using one event stream for live and replay;
- interpretations of ambiguous points in the brief;
- one thing that would be done differently with more time.

The architecture document shows the components, the event flow and the dependency rule. Both are drafted in full for the candidate to reword in their own voice.

**Blocked by:** 11

**Status:** ready-for-agent

- [ ] DECISIONS is 500–1000 words, covers the three required topics, and cites observations from real runs
- [ ] Each alternative is listed with the reason it was rejected
- [ ] The architecture document has a component diagram, the event flow and the layer dependency rule
- [ ] Both are consistent with the glossary and the ADRs
