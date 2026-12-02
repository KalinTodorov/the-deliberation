# Decisions

Terms follow [`GLOSSARY.md`](GLOSSARY.md). Run IDs refer to
[`docs/tuning-log.md`](docs/tuning-log.md), which holds the evidence.

## 1. Prompt design

Each role has one static prompt in `prompts/`, written around what the role is
judged on and what it pays for. The Proposer is a delivery-accountable product
architect who bears the cost of scope creep, so it has a reason to hold a
position. The Critic is a governance and risk architect,
judged on Challenges that change the Proposal or draw a reasoned defence, not
on how many it raises. Arguing through concrete CRM scenarios (confidentiality,
contacts who leave, countries dormant by design) keeps its Challenges specific. The facts of
each Round go into a briefing, never into the prompt.

The first drafts failed as the brief predicts. Changes 2–4 in the tuning log,
each tested on real runs, fixed four problems:

- **Inflated severity.** In the baseline, 34 of 37 Challenges were blocking.
  The Critic met every revision with a new one, and three of five runs hit
  the Round Ceiling. Fix: "blocking" means a delivery lead would refuse to
  start building, and a corner case of a fresh revision is minor.
- **Agents writing policy.** The Proposer invented confidentiality rules, and
  the Critic spent Rounds probing them. Fix: the Proposer names a deciding role
  instead, and the Critic escalates agent-made policy. Every run in the next
  six runs escalated policy to a named role.
- **A chain I wrote myself.** Two prompt lines kept late Rounds going: the
  Proposer volunteered its own flaws, and the Critic withheld the signal while
  waiting for something to attack. Removing both ended it.
- **Defences recorded as agreement.** Once runs ended in Round 2, the Proposer
  defended in only one of six. The Critic's boundary Challenges granted the
  boundary and asked for a compensating control, which invites a revision. Now
  they must argue that the boundary should move, and keeping one counts as a
  defence. Defences rose to 9 of 12 runs, each with a concrete reason:
  transliterated name matching stays out because it would break the 5%
  false-positive ceiling.

A cooler Critic (temperature 0.3) was tried and dropped: its strictness went
into severity, not quality, and its retries repeated the first answer.

## 2. Termination

Agents act on a shared **Ledger** of identified items (ADR 0002): every turn is
a schema-validated tool call that defends, revises or concedes (Proposer) or
resolves, maintains or escalates (Critic). That makes "done" checkable. After
every Round the engine checks, in order:

1. **Satisfied.** The Critic's signal counts only from Round 2 with no
   Blocking Challenge open; otherwise it is rejected with reasons and the debate
   goes on. Open Minor Challenges go to humans as Open Questions.
2. **Stalemate.** Two Rounds in a row with no substantive Ledger change (a
   defend or maintain is not a change). Open Challenges become Contested Open
   Questions, with both positions.
3. **Round Ceiling** (6). A backstop, not the intended ending.

Two limits push the Critic to converge: at most three new Challenges per Round,
and from Round 3 only blocking ones against items changed that Round.

Alternatives considered:

- **A plain round counter.** It ends on time, not content: a settled debate is
  padded, an unsettled one cut off silently. It survives only as the ceiling.
- **A judge decides.** A third model replaces one unverifiable opinion with
  another, costs a call every Round, and takes the signal from the Critic,
  which the brief says must give it.
- **Convergence only.** Stopping when the Ledger stops changing cannot tell
  agreement from two sides that have stopped moving. It survives as Stalemate, which ends with
  Contested questions, not with agreement.
- **Trusting the Critic's flag alone.** "Satisfied" would then mean nothing
  that can be checked.

After tuning, all 12 runs ended satisfied, 11 in 2–3 Rounds, and so did all
nine golden-batch runs, in 2–4. No real run produced a rejected signal, so only the scripted tests
show that path; validation guarantees a valid ending rather than hoping for one.

**The Eval's Grader is not that judge.** It runs only after a Deliberation has
ended, reads only the finished Decision Document, and has no say in how any
debate ends; the Critic still gives the signal and the engine still checks it.
What it judges is fixed before the run: the Hidden Ambiguities and Target
Question that `docs/example-requests.md` sets for each example request. Every
verdict quotes its evidence from the document, so a reviewer can check the
Grader rather than trust it, and a failed grading is reported apart, never as
"missed". The Grader is DeepSeek V4.1 Flash at temperature 0, another family
from the default debate models (Nvidia), so the baseline never grades a
model's own work; an Eval on the DeepSeek paid set would, and its report names
both. The committed baseline (`evals/20261203-004806/`, the configured default
models): **21/21 runs completed · 63/95 Hidden Ambiguities surfaced (25 partly, 7 missed) · 20/21 Target Questions reached**.
The debates find the decision that matters (the one miss is `right-contact`)
more reliably than they cover every gap: a quarter of the Hidden Ambiguities
are only partly raised, which is where prompt tuning should go next.

## 3. Other choices

- **The Ledger.** The Disagreement Score (2 × open Blocking + 1 × open Minor)
  is computed, not self-reported, and the Decision Document is assembled from
  the Ledger: the Summarizer writes only prose, so it cannot invent or drop a
  decision. The cost is heavier turns.
- **OpenRouter** (ADR 0003). One key gives every model family, so each role's
  model is configuration. Proposer and Critic should come from different
  families, but for cost the tuning used DeepSeek in every role and the free
  defaults are both Nvidia models: the separation is possible, not yet tested.
- **One event stream.** The service only emits events; the console, the trace
  file and the live log are sinks. A live run and its replay are the same data,
  so the demo has an offline fallback.

## 4. Interpretations of the brief

- **"Minimum 2 rounds."** A Round is one Proposer turn and one Critic turn,
  with the opening Proposal included. A signal is valid from Round 2: after
  two Critic reviews and one Proposer response.
- **"Satisfied"** means no Blocking Challenge is open. Minor ones pass to humans
  rather than block the ending.
- **"Cannot simply agree."** The prompts enforce it; the engine flags short
  concessions and unanswered Challenges.
- **Scoring.** Both kinds: a computed Disagreement Score, and self-reported
  Confidence checked against the open Blocking Challenges.
- **"300 lines."** The engine (domain and application) is about 1,200 lines
  without docstrings, mostly Ledger rules: larger than the brief suggests.

## 5. With more time

I would catch turns whose message describes actions they did not record. In
golden run 215345, both Round 2 turns described revisions and escalations in
prose but recorded none, even after the re-ask. The Round was lost. The engine could re-ask for each Ledger ID the message names
without a matching action. Unlike today's all-or-nothing re-ask, that would also
catch a turn that answers only some Challenges (215338).
