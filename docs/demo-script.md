# The five-minute demo

A talk track for showing The Deliberation Engine: problem → live run → paced
replay of the key moments → tour of the code layers → cost. Every pause point
below names a committed golden run and the exact step (the `n / total` counter
in the viewer's control bar), so the demo works even if the live run misbehaves.

## Before you start

- `uv sync --all-extras`, then `uv run deliberation serve` in a terminal you
  can show.
- Browser tab A: http://127.0.0.1:8000 — for the live run. With
  `OPENROUTER_API_KEY` in `.env` the **● Live run** button is armed; without
  it, live runs are off and the fallback below is the plan.
- Browser tab B:
  http://127.0.0.1:8000/#20261202-215334-the-crm-should-alert-us — the
  "goes cold" golden run, at step `1 / 9`.
- Editor open at [`docs/architecture.md`](architecture.md).
- Optional third tab:
  `#20261202-215345-project-managers-should-be-able` — the four-Round run with
  the flagged protocol slips, for the "show me something going wrong" question.

## The track

### 0:00–0:40 — The problem

> "A feature request arrives as one vague sentence: *the CRM should alert us
> when our relationship with a country goes cold.* Before anyone builds, a
> team would argue it into shape — scope, assumptions, success criteria, the
> questions only a human can answer. This system does that argument with two
> agents: a Proposer who owns delivery and pays for scope creep, and a Critic
> who is judged on objections that change the proposal, not on how many it
> raises. They act on a shared Ledger of items, and the engine — not the
> agents — decides when the debate is done. The output is a Decision Document
> a team can build from."

### 0:40–1:10 — Start a live run

In tab A press `N` (or **● Live run**), choose the free model set, pick the
"goes cold" example request, press **Start**.

> "This is a real run against real models through OpenRouter. Every turn is a
> schema-validated tool call, and every event the engine emits arrives here
> as it happens — the same events a replay reads from a file."

Point at the opening Proposal arriving (blue card), then the "is writing"
placeholder while the Critic works. A run takes a few minutes — the golden
"goes cold" run took 138 seconds on the paid profile, and free models can be
slower; it keeps running in this tab while you move on.

### 1:10–2:40 — Paced replay of the key moments

Switch to tab B (the golden run `20261202-215334-the-crm-should-alert-us`,
recorded 2026-12-02, unedited). Step with `→` / `Space`; pause on exactly
these steps:

| Pause at | What is on screen | What to say |
| --- | --- | --- |
| `3 / 9` | Critic's opening review: three new Challenges | "Two blocking, one minor. C1: a fixed 60/90-day rule calls countries that are dormant *by design* permanently cold — the digest cries wolf until the real lapse is ignored. C2: 'last engagement 3 days ago' computed over records the coordinator cannot open is a disclosure, not an aggregate. Each Challenge carries a concrete CRM scenario, not a vague worry." |
| `5 / 9` | Proposer's Round 2: `revise C1`, `revise C2`, `defend C3` | "Watch the actions, not just the prose. S1 gains a 'dormant by design' marker; A3 is rewritten to compute per recipient. But C3 — who receives alerts for a vacant post — is *defended*: that decision belongs to the Operations lead, and the Proposer refuses to invent policy. It also refuses per-country thresholds while revising: ~100 configurable numbers with no single answer to 'why is this country cold'." |
| `6 / 9` | Critic's Round 2: `escalate C1`, `escalate C2`, `escalate C3` | "The Critic accepts the revisions but escalates all three to named humans — Operations lead, data protection officer — because agent-made policy is not the agents' to close. It also leaves two residuals for the delivery team. With nothing Blocking left open, it signals satisfaction — the engine accepts the signal, as the next two steps show." |
| `7 / 9` | `round_scored`: 0, change −5 | "The score is computed from the Ledger — 2 per open Blocking Challenge, 1 per Minor — not self-reported. The signal only counts from Round 2 with nothing Blocking open; the engine would reject it otherwise." |
| `D` | the Decision Document tab | "Escalated Challenges become Open Questions with a suggested deciding role and the scenario that makes each matter. Key Tensions quotes the actual disagreement. The Summarizer wrote only the Summary prose; every fact and fate here comes from the Ledger, so it cannot invent or drop a decision." |

If asked for a run where something goes wrong, switch to
`20261202-215345-project-managers-should-be-able` (18 events): pause at
`5 / 18`–`7 / 18` (three `rule_violation` cards — the Round 2 Proposer answered
no Challenge, even after the engine's re-ask), `10 / 18` (the Round scores 5
again, change 0 — a lost Round, flagged honestly) and `17 / 18` (it still ends
`satisfied` in Round 4). "The engine kept the Ledger honest: nothing the
agents described in prose but did not record reached the Decision Document."

### 2:40–3:40 — Tour of the code layers

Show [`docs/architecture.md`](architecture.md) (or the packages in
`src/deliberation/`):

> "Four layers, ports and adapters. The **domain** is pure — the Ledger, the
> Challenge admission rules, termination, scoring, the Decision Document — no
> I/O. The **application** is the loop: ask, apply, score, decide; it reaches
> the outside world only through ports. **Infrastructure** adapts OpenRouter,
> the run folder, the console. **Interfaces** are the CLI, the HTTP server and
> this viewer — plain HTML and JS, no build step. Two import-linter contracts
> enforce the dependency rule in CI, so the whole engine runs against a
> scripted fake LLM: every termination path is tested without a key or a
> network. Agent behaviour lives in `prompts/*.md`, readable without the code,
> and `docs/tuning-log.md` records what each prompt change did on real runs."

### 3:40–4:10 — Cost

Open the **Tokens, latency and cost** panel in tab B (or the Run Stats at the
bottom of the Decision Document):

> "Every turn records its tokens, latency and cost. This run: about 53,000
> tokens, $0.0109, 138 seconds. The three golden runs together cost $0.0541;
> the whole nine-run tuning batch $0.1431, on DeepSeek V4.1 Flash. The default
> profile runs on free OpenRouter models — about 50 requests a day, enough for
> a demo. Cost is a configuration choice per role, not a code change."

### 4:10–5:00 — Close

Back to tab A. If the live run finished, open it from the picker:

> "And here is the run we started five minutes ago — same timeline, same
> data, because a replay is just the trace file the live stream wrote."

If it is still running, narrate the placeholder and the score panel updating;
if it failed, use the fallback story below. Leave the last minute for
questions.

## Fallback plan

The demo degrades gracefully; only the live run needs the network and a key.

- **No network, or no API key.** Skip 0:40–1:10 entirely. The server starts
  without a key, the launcher says live runs are off and why, and the golden
  replays are the demo — the talk track above works unchanged from tab B.
  Start the track at the problem, go straight to the paced replay, and say:
  "These runs are committed to the repo, so the demo works offline."
- **The live run fails mid-demo.** It ends on an error card (`run_failed`)
  and no Decision Document is written. Say: "That is the failure path — a
  second invalid output aborts the run rather than emitting a half-written
  decision." Switch to tab B and continue the replay; nothing else changes.
- **The live run is slow** (free models can queue). Do not wait on it: the
  replay and the code tour fill the time, and you return to tab A at the end
  whatever state it is in.
- **The server will not start** (port taken): `uv run deliberation serve
  --port 8001`. If Python itself fails, the deliverable is still readable:
  open `runs/samples/*/decision.md` in the editor and walk the same sections.
- **Tests as proof, offline:** `uv run pytest` runs the whole suite, including
  a replay of each golden run with no API key, in seconds.

## Likely interviewer questions

**Why two agents instead of one model asked to critique itself?**
Incentives. The Proposer is accountable for delivery and bears the cost of
scope creep; the Critic is judged on Challenges that change the Proposal or
draw a reasoned defence. One model has no opposing incentive, and its
"disagreement" is unverifiable. Here the disagreement is a Ledger the engine
scores.

**How do you know the debate is actually done?**
The engine checks, in order: satisfied (the Critic's signal, valid only from
Round 2 with no Blocking Challenge open — otherwise rejected with reasons),
stalemate (two Rounds with no substantive Ledger change, ending in Contested
Open Questions, not agreement), and a Round Ceiling of 6 as a backstop.
"Satisfied" is a checkable state, not a flag we trust.

**Why a Ledger and tool calls instead of free-form chat?**
Every turn is a schema-validated set of actions — revise, defend, concede,
resolve, maintain, escalate — applied to identified items. That makes the
score computed, the ending checkable, and the Decision Document assemblable
from facts. The Summarizer writes prose only; it cannot invent or drop a
decision.

**Why no third "judge" model?**
It replaces one unverifiable opinion with another, costs a call every Round,
and takes the signal away from the Critic, which the brief says must give it.
The alternatives and why they lost are in `DECISIONS.md` §2.

**How do you stop them agreeing politely, or arguing forever?**
Both were real failures in tuning. The Critic must argue that a boundary
should move, not grant it and ask for a compensating control; keeping a
boundary is recorded as a defence. Severity rules stop "blocking" inflation
(34 of 37 Challenges were blocking in the baseline). Two prompt lines that
kept late Rounds going were removed. After tuning the Proposer defends in 9
of 12 runs, and all 12 end satisfied — 11 of them in 2–3 Rounds. The evidence
is in `docs/tuning-log.md`.

**What did tuning actually change?**
Four findings, each tested on real runs: inflated severity, agents writing
policy instead of escalating it to a named role, a self-inflicted
revise→challenge chain, and defences recorded as agreement. The log records
what each run showed, what changed and the effect.

**What does a run cost?**
About $0.01–0.02 on DeepSeek V4.1 Flash; the three golden runs cost $0.0541
in total. The default profile uses free models. Every turn's tokens, latency
and cost are in the trace and the viewer.

**Both roles use the same model — isn't that a weakness?**
It is a cost trade-off, stated in `DECISIONS.md`: each role's model is
configuration, so different families are one `--set` away, but the separation
is not yet tested. A cooler Critic (temperature 0.3) was tried and dropped:
strictness went into severity, and its retries repeated the first answer.

**How do the tests run without an API key?**
The LLM port is the seam: a scripted fake returns canned tool-call arguments,
one conversation per termination path, and the service runs end to end against
it. The golden runs are also replayed in tests with no key. Import-linter
contracts keep I/O out of the core so this stays true.

**What breaks, and what would you fix next?**
A turn whose message describes actions it did not record: in golden run
215345 both Round 2 turns did this, even after the re-ask, and the Round was
lost — flagged, not hidden. The re-ask covers a turn that answers *no*
Challenge, not one that answers only some. Next: re-ask per Ledger ID the
message names without a matching action (`DECISIONS.md` §5).

**Why hand-rolled orchestration and OpenRouter?**
ADR 0001: the loop is small and every step must be observable and testable;
a framework would hide the protocol the brief asks for. ADR 0003: one key
gives every model family, so each role's model is configuration, and calls
are routed only to providers that support every parameter sent.

**The brief suggested ~300 lines; the engine is ~1,200. Why?**
The checkable protocol is where the substance is: Ledger rules, Challenge
admission, termination, scoring and Decision Document assembly. The
orchestration loop itself is small; the rules it enforces are not
(`DECISIONS.md` §4).
