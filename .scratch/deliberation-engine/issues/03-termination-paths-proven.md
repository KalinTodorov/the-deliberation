# 03: Every way a deliberation can end, proven by tests

**What to build:** Every way a Deliberation can end, and every enforcement rule, is shown working by a test without any network access. Each path gets its own scripted conversation through the LLM port, and edge cases that would need awkward scripts are tested directly against the domain functions.

**Blocked by:** 02

**Status:** ready-for-agent

- [x] Signal in Round 1 → rejected with a reason, and the Deliberation continues
- [x] Signal while a Blocking Challenge is open → rejected with the IDs of the open Blocking Challenges
- [x] Valid signal with Minor Challenges still open → Termination Reason `satisfied`, minor ones auto-escalated
- [x] Two quiet Rounds → `stalemate`, open Challenges become Contested Open Questions
- [x] Round Ceiling reached → `ceiling`, open Challenges become Contested
- [x] Invalid agent output → one retry with the validation error, which then recovers
- [x] Invalid output twice → a run-failed event and a clean abort
- [x] Domain tests: per-Round Challenge limit, late-Round severity and targeting, a revision with no change, a concession on a gap, unanswered-Challenge and weak-concession flags, fate precedence, score and its change, confidence gaps, policy validation
