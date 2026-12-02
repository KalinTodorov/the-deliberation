# 10: Tune the prompts on the "goes cold" request

**What to build:** Repeated real runs of the "goes cold" request, with the prompts refined until the Deliberation shows real tension and ends at the right moment. The main risks are a Proposer that concedes too easily, a Critic whose Challenges are generic or inflated, a Satisfaction Signal given too early, and wasted Rounds. Each prompt change is recorded with what was observed, what changed and why. These notes are source material for DECISIONS.

**Blocked by:** 03, 05

**Status:** ready-for-agent

- [ ] The Proposer defends at least one position with a concrete counter-argument in most runs
- [ ] Every Challenge targets an item or a named gap and carries a CRM-specific scenario
- [ ] Runs usually end in 2–4 Rounds through `satisfied`, or through a justified `stalemate`
- [ ] At least one Open Question is escalated to a named deciding role
- [ ] A tuning log records each change: what was observed, what changed, and the effect

**Notes:** Tune on strong models: `uv run deliberation run --config config/engine.strong.yaml --request-file inputs/goes-cold.md` (Sonnet 5.5 Proposer, GPT-5.6 Terra Critic, Haiku 5.5 Summarizer; paid, so the OpenRouter account needs credits). Baseline from ticket 05 on the free Nemotron models: Challenges were scenario-based and targeted, but in six runs the Proposer never defended, only revised or conceded, and it opened at 0.85 Confidence against two Blocking Challenges. The first thing to check is whether strong models defend under the current prompts before changing any wording. That baseline already leans towards defending: the Proposer is told to presume its scope sound and test each Challenge against its items, and the Critic must test at least one deliberate boundary in its opening review.
