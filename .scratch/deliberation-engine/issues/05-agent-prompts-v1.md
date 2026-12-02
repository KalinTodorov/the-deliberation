# 05: First full drafts of the agent prompts

**What to build:** The three system prompts, each in its own document kept apart from the code, so that a reviewer can read how the agents are meant to behave without reading any control flow.
- **Proposer:** a delivery-accountable product architect who owns the scope. Its opening Proposal surfaces Assumptions and contains concrete, challengeable items, explicit out-of-scope items and measurable Success Criteria. It answers every open Challenge, defends with real counter-arguments, concedes only when it can name the convincing argument, and pushes back on scope creep.
- **Critic:** a governance and risk architect. Each Challenge targets a specific item or a named gap and comes with a concrete CRM scenario and a resolution hint. It uses blocking severity honestly, gives verdicts without repeating itself, escalates policy decisions to a named role, and never signals in Round 1.
- **Summarizer:** reports faithfully what was agreed and where tension remains.

**Blocked by:** 04

**Status:** done (the defended-position check moved to 10)

- [x] Each prompt states the role's incentives, its quality bar, and good/bad examples of a turn
- [x] The Critic's prompt lists the CRM risks to probe: confidentiality, cross-team visibility, contact lifecycle, variation across about 100 countries and relationships dormant by design, thresholds and false positives
- [x] Only per-Round facts go into the briefings; all behavioural guidance lives in the prompts
- [ ] One real run shows clearly different behaviour: at least one defended position and scenario-based Challenges

**Notes:** Scenario-based Challenges are there: in the run of 2026-12-02 16:17 on the free Nemotron models, each Challenge targeted an item (A1, A2, A5, SC3) with a CRM scenario (dormant countries, off-CRM engagement, gaming the false-positive metric), and the Critic held the signal in Round 1. That run stopped in Round 3 on the free tier's daily limit. A defended position is not there yet: across six free-model runs the Proposer only revised or conceded, never defended. Behaviour tuning is deliberately deferred to ticket 10 on strong models (`config/engine.strong.yaml`); this ticket delivers the prompts, the facts-only briefings and the infrastructure to run either profile.
