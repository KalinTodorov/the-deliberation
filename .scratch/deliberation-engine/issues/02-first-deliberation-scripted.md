# 02: First complete deliberation, using a scripted fake model

**What to build:** A full Deliberation runs end to end against a scripted fake model and ends on a valid Satisfaction Signal in Round 2. The Proposer and Critic each get a briefing containing the System Context, the Feature Request, the current Ledger and the other agent's latest turn. The Summarizer gets the full transcript. The deliberation service only emits events: the console prints each Round as it happens, a JSON-lines trace records every event, and the Decision Document is written as validated JSON and as Markdown in the run's own folder. This establishes the main test seam: the LLM port.

**Blocked by:** 01

**Status:** ready-for-agent

- [x] A scripted fake LLM client returns canned tool-call arguments in order
- [x] An integration test runs a full Deliberation through the LLM port and checks the event sequence and the Decision Document
- [x] The console shows each Round's turns, actions, scores and the termination as they happen
- [x] Each run folder contains the trace, the decision JSON and the decision Markdown
- [x] The Decision Document contains scope in/out with provenance, assumptions with fates, rejected items, Open Questions, key tensions, trajectory and confidence gaps
- [x] Open Questions and fates come from the Ledger; drafts the Summarizer writes for unknown Challenges are ignored
