# 01: Get the existing engine passing every check, with CI

**What to build:** A reviewer can clone the repo, install it with one command, and see the existing domain and application code pass every quality gate locally and in CI. Before anything is built on top of it, the Critic's new-challenge admission rules (an existing target, the per-Round limit, late-Round severity and targeting) are restructured into a single readable list of rules. IDs assigned during a Critic turn line up with the turn's new Challenges, with a gap marked for each one that was dropped. Spec: `docs/SPEC.md`.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [x] One-command install succeeds on a clean machine
- [x] Lint and formatting checks pass on all source
- [x] Type checks pass, strict on the domain and application layers
- [x] Both architecture contracts pass (layer order; no I/O frameworks in the domain or application layers)
- [x] New-challenge admission reads as one ordered list of rules, each with its own rejection message
- [x] Assigned Challenge IDs line up with the turn's new Challenges, with dropped ones marked as gaps
- [x] A CI workflow runs lint, type checks, contracts and tests on every push
