# Prompt tuning log

Ticket 10: repeated real runs, with the prompts refined until the
Deliberation shows real tension and ends at the right moment. The baseline and
changes 1–2 were observed on the "goes cold" request (`inputs/goes-cold.md`);
from the effect of change 2 onwards every change is checked on three requests
that stress different trade-offs: `confidential-information.md`,
`automatic-contact-updates.md` and `duplicate-contacts.md`
(`config/example-requests.md` lists the gaps each one hides). Each entry records what was
observed, what changed and why, and the effect. These notes are source
material for the DECISIONS document. The last section records ticket 11:
the golden runs of the brief's three example requests, made on the change-4
prompts. Those golden runs were later replaced by the nine sample runs now in
`runs/samples/`, so the run IDs below are no longer in the repository.

All runs use the strong profile:

    uv run deliberation run --config config/engine.strong.yaml --request-file inputs/<request>.md

DeepSeek V4.1 Flash 1017 plays every role (Proposer and Critic at 0.7, the
Summarizer at 0); rules as in `engine.yaml` (signal from Round 2, Stalemate
after 2 quiet Rounds, ceiling 6, 3 new Challenges per Round, only blocking
Challenges against changed items from Round 3). The current `engine.yaml` has
since moved to signal from Round 3, ceiling 10, 5 new Challenges per Round and
the late-Round rule from Round 4. Counts below come from the
run traces (`runs/<run>/trace.jsonl`). "Escalated" lists the Challenges the
Critic escalated to a named role. Minor Challenges still open at a valid
signal go to the product owner by default and are not counted. Left out of
the tables are a check run with a Round Ceiling of 2 (201507) and three
runs interrupted before they ended (204915–204921).

## Baseline — the ticket 05 prompts on DeepSeek

Five full runs (2026-12-02 20:05–20:18).

| Run | Ending | Defends | Revisions | Challenges (blocking) | Escalated |
|---|---|---|---|---|---|
| 200557 | satisfied, Round 3 | 0 | 5 | 5 (4) | — |
| 200559 | ceiling, Round 6 | 2 | 4 | 7 (7) | C2 → data protection officer |
| 201820 | ceiling, Round 6 | 2 | 6 | 8 (7) | — |
| 201823 | satisfied, Round 5 | 0 | 8 | 8 (8) | — |
| 201827 | ceiling, Round 6 | 0 | 9 | 9 (8) | — |

**Observed.**

- *Protocol slips waste Rounds.* In about one turn in five, DeepSeek returned
  only `message` and `confidence`, with the action keys left out, and wrote
  its revisions or verdicts as prose in a 3–4,000-character message. Four of
  the five runs lost at least one Round this way: an opening with no items, a
  Round 2 that answered nothing (all three Challenges "unanswered", the Critic
  then `maintain`ing all three because the Ledger had not changed), or a
  Critic turn with no verdicts.
- *Challenges are good, severity is not.* Every Challenge targeted an item or
  a named gap and carried a CRM scenario (dormant countries, a coordinator on
  leave, a confidential contact feeding the digest). But 34 of 37 were
  blocking. After Round 2 the Critic attacked each revision with a new
  "blocking" contradiction in the revised wording, so three runs chained
  revise → blocking Challenge → revise until the ceiling.
- *The Proposer rarely defends.* 4 defends against 32 revisions; two runs
  never defended. Most Challenges were real gaps, so revising was often
  right, but corner cases of a fresh revision were also always revised.
- *Policy is designed, not escalated.* Confidentiality and cross-team
  visibility came up in every run. Only once was it escalated; otherwise the
  Proposer wrote its own policy (a DPO custodian with a standing read grant,
  redaction rules per channel) and the Critic spent Rounds on that policy's
  details.
- *Opening Proposals are large*: 18–25 items, each a surface to attack.
- *Confidence is honest*: no confidence-contradiction flags in any run.

## Change 1 — re-ask a turn that leaves out the actions it owes (engine)

**What changed.** A turn that owes actions but carries none — an opening
Proposal with no items, a Proposer turn that answers none of the open
Challenges, a Critic turn with no verdict on them — is re-asked once, naming
the IDs it owes. A second such turn is accepted, and the Ledger flags what it
left unanswered as before (`DeliberationService._ask`).

**Why.** The slips are model behaviour no prompt wording fully removes, and
each one costs a full Round and pushes the run towards the ceiling. Re-asking
costs one call; aborting would throw away a paid run.

**Effect** (observed together with change 2, which was applied at the same
time). The re-ask recovers most slips, not all. In two of the nine "goes
cold" runs, a Proposer turn still left all three Challenges unanswered
after the re-ask (203800, 204343). In the 24 runs on the three requests,
one opening Proposal arrived without items twice (211627). One turn
answered only some of its Challenges (211632), which the re-ask does not
cover by design.

## Change 2 — prompts v2: honest severity, policy escalation, focused openings

**What changed.**

- Both prompts: actions exist only in the structured fields; the message is a
  few sentences.
- Critic: *blocking* means a delivery lead would refuse to start building with
  it open; after the opening review a corner case of a fresh revision is
  minor unless the revision fails its own scenario; expect at most one
  blocking Challenge per Round after Round 1. Give the signal as soon as it is
  possible and nothing blocking is open. Escalate a Challenge the Proposer
  answers with a policy rule of its own, instead of probing that rule.
- Proposer: does not decide policy — keeps items policy-neutral (existing
  access rights) and names the deciding role; defends when a Challenge asks
  for a build-time detail or a policy decision; keeps the opening Proposal to
  about a dozen items.

**Why.** Inflated severity and agent-made policy were what kept runs going to
the ceiling; the large opening fed both.

**Effect.** On "goes cold" (nine runs, 20:31–20:46) every run ended
`satisfied` in 2–4 Rounds, and opening Proposals fell to 14–19 items. Then
six runs on the three requests (20:55):

| Run | Request | Ending | Defends | Revisions | Challenges (blocking) | Escalated |
|---|---|---|---|---|---|---|
| 205514 | confidential | satisfied, Round 5 | 0 | 7 | 6 (4) | C2, C4 → Head of Operations with the DPO |
| 205516 | confidential | satisfied, Round 6 | 1 | 8 | 9 (6) | C2 → data governance owner |
| 205518 | contact updates | satisfied, Round 4 | 0 | 7 | 7 (4) | C6 → Operations leadership |
| 205520 | contact updates | satisfied, Round 3 | 2 | 4 | 6 (3) | C2, C4 → CRM data owner |
| 205522 | duplicates | satisfied, Round 5 | 0 | 6 | 6 (3) | C2 → data governance owner |
| 205524 | duplicates | satisfied, Round 2 | 1 | 2 | 5 (2) | C1 → data governance owner |

- *Protocol slips are gone*: after any re-ask, the Ledger flagged no open
  Challenge as unanswered.
- *Policy is now escalated in every run*, each time to a named role: who may
  see an ownerless record, what a merged record's visibility becomes, who owns
  the source of appointment changes.
- *Severity is more honest* (22 of 39 blocking, against 34 of 37), and the
  opening Proposals stay at 13–14 items.
- *Still too long, and still few defences.* Three runs took 5–6 Rounds and
  half never defended (4 defends against 34 revisions). Both come from one
  loop. From Round 3 the Critic raised one "blocking" Challenge per Round
  against the wording the Proposer had just revised: an undefined "inactive"
  state, a record in two scopes, two items whose wording disagreed. The
  Proposer revised each one, adding clauses that the next Challenge attacked.
  Two prompt lines fed the loop. The Proposer was told to name in its message
  any item that must change, so it volunteered its own residual flaws. The
  Critic was told not to signal over a defect it could not yet raise and to
  wait for a changed item to attack. In run 205522 that cost a whole Round in
  which nothing was open: the Critic held the signal over a flaw the Proposer
  had volunteered.

## Change 3 — prompts v3: close the late-Round chain

**What changed.**

- Critic: against freshly revised wording, an undefined trigger, a precedence
  between two rules, two disagreeing wordings and a few-record edge case are
  always minor; a revision is blocking only if it fails its own scenario or
  opens a new leak or data loss. One blocking Challenge per Round is "a
  ceiling, not a quota". A defect it can no longer raise does not hold back
  the signal: it names it as a residual for delivery.
- Proposer: does not volunteer flaws in its own items unless they make the
  scope unsafe. From Round 3, runs a Challenge's scenario against its revision
  and defends with the reading delivery applies when the revision still does
  its job, since every added clause is a new surface.

**Why.** The late chain was the main source of both wasted Rounds and the
missing defences, and the two prompt lines that sustained it were ours.

**Effect.** Six runs (21:06):

| Run | Request | Ending | Defends | Revisions | Challenges (blocking) | Escalated |
|---|---|---|---|---|---|---|
| 210641 | confidential | satisfied, Round 2 | 0 | 3 | 6 (2) | C2 → DPO with the Head of Operations |
| 210643 | confidential | satisfied, Round 2 | 0 | 2 (1 concede) | 5 (2) | C2 → Head of Operations with the DPO |
| 210645 | contact updates | satisfied, Round 2 | 0 | 2 | 3 (1) | C1 → data-protection lead |
| 210647 | contact updates | satisfied, Round 2 | 0 | 3 | 6 (2) | — |
| 210649 | duplicates | satisfied, Round 3 | 0 | 5 | 5 (2) | C1, C5 → access-policy owner |
| 210652 | duplicates | satisfied, Round 3 | 1 | 4 | 5 (2) | — |

- *The chain is gone.* Every run ended `satisfied` in 2–3 Rounds, with no
  Round spent waiting; blocking Challenges fell to 11 of 30.
- *Escalation held* in four of six runs, each to a named role.
- *Defences fell to one in six runs.* With the debate now ending in Round 2,
  the opening Challenges are the Proposer's only chance to defend, and it
  revised all of them. Reading the answers, several were defences recorded as
  revisions. In 210647 the Proposer kept X1 (no external detection) and
  "defended the boundary concretely", but as a `revise` that restated the
  reason. In 210649 it kept X4 (no cross-country matching) and named the lost
  case. The Critic set this up. Its "boundary" Challenges granted the
  boundary and asked for a compensating control: "owner-driven classification
  is a sound long-term model, but the transition has no state". Revising is
  the natural answer to that, so the deliberate boundary was never really
  tested.

## Change 4 — prompts v4: test the boundary itself, and record a kept one as a defence

**What changed.**

- Critic: the opening boundary Challenge must argue that the excluded
  capability be built or the threshold moved; "the exclusion is reasonable,
  but it leaves a gap" is a gap Challenge.
- Proposer: keeping a boundary is a `defend`, even with a compensating item
  beside it (added as a new item linked through `answers_challenge`); `revise`
  a boundary only when it moves.

**Why.** The ticket needs real tension on at least one position per run. The
Critic was not producing it, and the Proposer was recording the tension it did
have as agreement.

**Effect.** Twelve runs, in two batches on unchanged prompts (21:10 and
21:16):

| Run | Request | Ending | Defends | Revisions | Challenges (blocking) | Escalated |
|---|---|---|---|---|---|---|
| 211044 | confidential | satisfied, Round 2 | 0 | 3 | 5 (2) | C3 → Data Protection & Security lead |
| 211046 | confidential | satisfied, Round 2 | 2 | 1 | 4 (1) | — |
| 211048 | contact updates | satisfied, Round 3 | 1 | 3 | 4 (0) | C6 → data protection officer |
| 211051 | contact updates | satisfied, Round 2 | 1 | 2 | 6 (2) | C3 → owner of the CRM's access model, with the DPO |
| 211053 | duplicates | satisfied, Round 2 | 1 | 2 | 6 (2) | C2 → data protection officer |
| 211055 | duplicates | satisfied, Round 3 | 1 | 7 | 6 (3) | C4 → Operations lead (CRM data owner) |
| 211627 | confidential | satisfied, Round 5 | 1 | 4 | 5 (3) | — |
| 211630 | confidential | satisfied, Round 2 | 0 | 3 | 6 (3) | — |
| 211632 | contact updates | satisfied, Round 2 | 0 | 2 | 5 (1) | C3 → the CRM's access-rights owner |
| 211634 | contact updates | satisfied, Round 2 | 1 | 2 | 6 (1) | C1 → CRM data owner (Operations Director) |
| 211636 | duplicates | satisfied, Round 3 | 2 | 3 | 5 (3) | C1 → CRM data owner |
| 211639 | duplicates | satisfied, Round 2 | 2 | 1 | 6 (1) | — |

- *The Proposer now defends in 9 of 12 runs* (12 defends against 33
  revisions), and the defences are concrete. Field-level redaction stays out
  because it would multiply the no-trace rule across every field. Detection
  stays out because no personnel feed exists, so "detection" would be the same
  human act under another name. Transliterated matching stays out because it
  would break the 5% false-positive ceiling. Bulk merging stays out because
  per-merge reversal cannot undo thousands of merges on confidential records.
  Each defence came with a compensating item linked to the Challenge, and the
  Critic resolved it on that reason.
- *The boundary Challenges now argue against the boundary itself*: build
  detection, include transliterated names, allow bulk resolution.
- *Endings held*: 11 of 12 runs ended `satisfied` in 2–3 Rounds. Run 211627
  took 5 because its opening Proposal arrived without items twice; the
  engine accepts the second slip, so Round 1 was lost. Its later Challenges
  were blocking by the new rule, since each revision opened a way for
  restricted records to reach external guests.
- *Escalation to a named role* happened in 8 of 12 runs, most often to the
  data protection officer or the CRM data owner. The other four ended with only
  minor questions, which go to the product owner.

## Change 5 (tried, not kept) — a cooler Critic

**What changed.** For one batch, the Critic ran at temperature 0.3 instead of
0.7 (`--set critic.temperature=0.3`). The idea: the Proposer should be
inventive and the Critic strict, and with one model on both sides a
temperature gap would also separate the roles.

**Effect.** Six runs (21:41), against the twelve change-4 runs at 0.7:

| Run | Request | Ending | Defends | Revisions | Challenges (blocking) | Escalated |
|---|---|---|---|---|---|---|
| 214112 | confidential | satisfied, Round 2 | 1 | 1 | 3 (2) | C2 → access-rights administrator |
| 214114 | confidential | satisfied, Round 2 | 1 | 2 | 5 (2) | C2 → Data Governance Board |
| 214116 | contact updates | satisfied, Round 5 | 1 | 7 | 8 (6) | C2, C8 → Data Owner/Security Lead; C6 → regional director |
| 214119 | contact updates | satisfied, Round 3 | 1 | 4 | 5 (3) | — |
| 214121 | duplicates | satisfied, Round 5 | 4 | 5 | 5 (2) | C1 → data owner (executive-level staff) |
| 214123 | duplicates | satisfied, Round 3 | 0 | 5 | 5 (3) | C4 → CRM system owner with the security lead |

- *Strictness went into severity, not quality*: 18 of 31 Challenges were
  blocking, against 22 of 64 at 0.7. In 214116 the Critic chained blocking
  Challenges against S4 until Round 5.
- *The re-ask stopped working.* In 214121 the Critic's Round 3 and Round 4
  turns carried no verdicts, both on the first try and on the re-ask: at 0.3
  the retry repeats the first answer. That cost two Rounds. Change 1 relies on
  the second attempt being different.
- *More defences, but not more tension*: 4 of the 8 came from 214121, where
  the Proposer answered the same two Challenges again while the Critic was
  silent.

**Decision.** The Critic stays at 0.7. Strictness belongs in the prompt's
severity rules, which change 3 already sharpened, not in a lower temperature.
The sample is small: six runs.

## Where the ticket stands

| Criterion | Result after change 4 (12 runs) |
|---|---|
| Every prompt change checked on all three requests | Changes 2–4: 6, 6 and 12 runs across the three |
| The Proposer defends in most runs | 9 of 12 |
| Every Challenge targets an item or a named gap, with a CRM scenario | Every admitted Challenge. The engine dropped 7 of the 149 raised in the 24 runs because they named neither, 3 of them in 211627, where the opening had no items to target |
| Runs end in 2–4 Rounds through `satisfied` or a justified `stalemate` | 11 of 12 `satisfied` in 2–3 Rounds; one in 5 after a lost opening |
| At least one Open Question escalated to a named deciding role | 8 of 12 runs |

**Left open.** The Proposer and Critic share one model in the strong profile,
which trades story 31's separation of model families for cost (ADR 0003). An
opening Proposal that arrives without items after the re-ask still costs a
Round. The re-ask covers a turn that answers no open Challenge, not one that
answers only some of them (run 211632).

## Golden runs (ticket 11) — the three example requests

**What ran.** Nine runs on the change-4 prompts, three each of the brief's
example requests: "goes cold" (`goes-cold.md`), "right person to contact"
(`right-contact.md`) and "full engagement history"
(`engagement-history.md`). One batch, 2026-12-02 21:53. No prompt changed: the
point was to see whether the two requests not yet tuned on expose a weakness
first.

| Run | Request | Ending | Defends | Revisions | Challenges (blocking) | Escalated |
|---|---|---|---|---|---|---|
| 215328 | goes cold | satisfied, Round 2 | 1 | 2 | 5 (2) | C1 → owner of the CRM's record-level access rights |
| 215334 | goes cold | satisfied, Round 2 | 1 | 2 | 3 (2) | C1, C3 → Operations lead; C2 → data protection officer |
| 215340 | goes cold | satisfied, Round 3 | 1 | 4 | 5 (2) | — |
| 215330 | right contact | satisfied, Round 2 | 1 | 2 | 4 (1) | C3 → executive-level owner of country engagement |
| 215336 | right contact | satisfied, Round 2 | 1 | 2 | 5 (1) | C1 → data owner for confidential contact records |
| 215342 | right contact | satisfied, Round 2 | 0 | 3 | 6 (2) | C1 → CRM data-access policy owner |
| 215332 | engagement history | satisfied, Round 2 | 1 | 2 | 5 (1) | C1, C2 → data protection / confidentiality policy owner |
| 215338 | engagement history | satisfied, Round 2 | 0 | 2 | 4 (3) | C2 → access-control owner |
| 215345 | engagement history | satisfied, Round 4 | 1 | 3 | 4 (3) | C1 → data owner for the CRM's access model |

- *No weakness specific to the new requests, so no prompt change.* They
  behave like the tuning set: the Proposer defends in 7 of 9 runs, every run ends `satisfied`
  in 2–4 Rounds, and 8 of 9 escalate to a named role. The Critic found the
  gaps `config/example-requests.md` lists: dormant-by-design countries and
  restricted engagement leaking through alert metadata (goes cold); contacts
  who change post or leave, and who owns the designation (right contact);
  other teams' confidential engagement (engagement history).
- *Access to restricted records is the recurring escalation.* Each request
  touches it. The Proposer keeps the CRM's existing access rights and the
  Critic hands the policy question to the data owner, which is the
  governance-over-design line the prompts aim for.
- *No Satisfaction Signal was rejected.* The Critic never signalled with a
  Blocking Challenge open or in Round 1. So the ticket's "rejected or
  justified signal decision" is met only by its weaker half. Every ending's
  Termination Reason states why the signal was valid. Only 215345 shows the
  Critic withholding a signal it could have given (Rounds 2–3, with Blocking
  Challenges named in its Confidence reason). The golden runs therefore have
  no rejected signal for the viewer to highlight (SPEC story 67); the
  termination-path tests cover that path.
- *Both known re-ask gaps showed* ("Left open" above). In 215338 the
  Proposer's Round 2 turn answered two of three Challenges and left C3
  unanswered. In 215345 the Proposer's Round 2 turn answered none, even after
  the re-ask: its message described revisions, but it recorded no Ledger
  action. The engine logged all three Challenges as unanswered. The Critic's
  turn in the same Round slipped the same way: its message names the Ledger
  gap and says it escalates C1 and adds two Challenges, but it recorded no
  verdict or Challenge, as the 0.3 Critic did in change 5. The Round scored 5
  again. The engine kept the Ledger honest, so nothing reached the Decision
  Document unrecorded, but the Round was lost. A message that describes
  actions the turn did not record is the next thing to fix.
- *Late minor Challenges were dropped by rule.* In 215340 the Critic raised two
  minor Challenges in Round 3, after the cutoff for new ones, and the engine
  dropped them. That left the run with no Open Questions.

**The golden runs.** One per request, copied unchanged into `runs/samples/`.
`tests/test_sample_runs.py` checks that each run's decision JSON and Markdown
match the Decision Document in its trace and that each run replays without an API key.

| Golden run | Why this one |
|---|---|
| `20261202-215334-the-crm-should-alert-us` | Two Blocking Challenges, both revised and then escalated: the dormant-by-design rule to the Operations lead, the per-recipient confidentiality rule to the data protection officer. The Proposer defends leaving the recipient for a vacant post to the Operations lead rather than inventing one, and, while revising, refuses per-country thresholds. |
| `20261202-215330-we-need-a-better-way` | The Proposer defends having no approval gate, because the designation would sit stale while sign-off is sought. While revising, it also keeps dormant countries on the reconfirmation clock, because that is where a stale contact costs most. Three Key Tensions. |
| `20261202-215345-project-managers-should-be-able` | Four Rounds, including a Round in which no Challenge was answered, flagged inline, and the access boundary defended and then escalated to the data owner. |

**Cost.** The nine runs cost $0.1431 in total; the three golden runs $0.0541
of it ($0.0109, $0.0215 and $0.0216), as each Decision Document's Run Stats
record.
