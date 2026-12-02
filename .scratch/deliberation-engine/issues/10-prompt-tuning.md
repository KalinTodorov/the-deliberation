# 10: Tune the prompts on three requests

**What to build:** Repeated real runs of three requests that stress different trade-offs — "confidential information" (`inputs/confidential-information.md`: governance, where policy must be escalated rather than designed), "automatic contact updates" (`inputs/automatic-contact-updates.md`: automation against human verification, external sources) and "duplicate records" (`inputs/duplicate-contacts.md`: concrete data-integrity rules the Proposer can defend) — with the prompts refined until the Deliberation shows real tension and ends at the right moment. The main risks are a Proposer that concedes too easily, a Critic whose Challenges are generic or inflated, a Satisfaction Signal given too early, and wasted Rounds. Each prompt change is recorded with what was observed, what changed and why. These notes are source material for DECISIONS.

**Blocked by:** 03, 05

**Status:** done

- [x] Every prompt change is checked on all three requests, not on one
- [x] The Proposer defends at least one position with a concrete counter-argument in most runs
- [x] Every Challenge targets an item or a named gap and carries a CRM-specific scenario
- [x] Runs usually end in 2–4 Rounds through `satisfied`, or through a justified `stalemate`
- [x] At least one Open Question is escalated to a named deciding role
- [x] A tuning log records each change: what was observed, what changed, and the effect

**Notes:** The baseline and changes 1–2 in `docs/tuning-log.md` were observed on the "goes cold" request; from the effect of change 2 onwards, runs use the three requests above. `docs/example-requests.md` lists the gaps each request hides, as a yardstick for whether the Critic found them. Tune on strong models: `uv run deliberation run --config config/engine.strong.yaml --request-file inputs/<request>.md` (Deepseek Proposer, Deepseek Critic, Deepseek Summarizer; paid, so the OpenRouter account needs credits). Baseline from ticket 05 on the free Nemotron models: Challenges were scenario-based and targeted, but in six runs the Proposer never defended, only revised or conceded, and it opened at 0.85 Confidence against two Blocking Challenges. The first thing to check is whether strong models defend under the current prompts before changing any wording. That baseline already leans towards defending: the Proposer is told to presume its scope sound and test each Challenge against its items, and the Critic must test at least one deliberate boundary in its opening review.
