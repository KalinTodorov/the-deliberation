# Agents communicate through a Ledger of identified items, not free prose

Every Assumption, Scope Item, Success Criterion and Challenge gets a stable ID. Each agent turn is schema-validated JSON that declares an explicit action against existing IDs (Proposer: defend / revise / concede; Critic: challenge / resolve / escalate), plus a free-text rationale. This makes termination checkable (the Satisfaction Signal can be verified against the Ledger), lets disagreement be computed instead of self-reported, and gives the Decision Document a factual basis. The cost is stiffer, more token-heavy turns and some prompt effort spent on the schema instead of on the persona.

## Considered Options

- **Free prose plus post-hoc extraction**: more natural dialogue, but termination would rely on the Critic's word alone, and "what was challenged" would have to be reconstructed by another LLM.
