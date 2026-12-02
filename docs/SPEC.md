# Spec: The Deliberation Engine

> Status: `ready-for-agent`. Kept here until an issue tracker is set up; move it there unchanged.
> Vocabulary follows `GLOSSARY.md`; architectural decisions follow `docs/adr/`.

## Problem Statement

The product team keeps receiving vague **Feature Requests** for the Government CRM (the
**System Context**), such as "alert us when a relationship with a country goes cold". They are
clear about intent and useless as a plan: key terms are undefined, the affected roles are not
named, confidentiality rules go unmentioned, and nothing says what success looks like.
Engineers and architects normally fix this through a slow back-and-forth of challenging
assumptions and negotiating scope, and the result is rarely written down in a form that shows
what was agreed, what was rejected and what is still waiting for a human decision.

Naive AI help makes this worse, not better. A single model asked to "refine this request"
tends to agree with itself and produce a confident, generic scope. Two agents left to chat
either agree straight away (trivial) or never stop (broken). Neither result can be trusted,
and neither shows *why* the scope ended up the way it did.

The candidate building this must also demonstrate the system live to an interviewer, who
will judge prompt craft, termination design, output quality and architectural clarity, and
who will question every design decision.

## Solution

A **Deliberation Engine**. Given a **System Context** and a **Feature Request**, it runs a
multi-**Round** **Deliberation** between two agents with opposed professional incentives:

- the **Proposer**, a delivery-accountable product architect who interprets the request and
  defends a concrete **Proposal**, and
- the **Critic**, a governance and risk architect who raises specific, scenario-based
  **Challenges** and alone may give the **Satisfaction Signal**.

The agents communicate through a shared **Ledger** in which every **Assumption**, **Scope
Item**, **Success Criterion** and **Challenge** has a stable ID and an explicit status. As a
result:

- **Termination can be verified.** A Deliberation ends only when the Critic signals
  satisfaction *and* the Ledger supports it, or on a detected **Stalemate**. The **Round
  Ceiling** exists only as a backstop.
- **Disagreement is measured, not narrated.** The **Disagreement Score** is computed from
  the Ledger every Round, alongside each agent's self-reported **Confidence**.
- **The output is grounded.** A **Summarizer** writes the prose of the final **Decision
  Document**. Every fact in it (scope, fates, provenance, **Open Questions**) is taken from
  the Ledger, so it cannot be invented.

Users run it with one command on the CLI. For the demo, a local web viewer shows the
Deliberation live, or replays a committed golden run step by step so the presenter can
narrate.

## User Stories

### Running a deliberation

1. As an engineer, I want to start a Deliberation with a single command, so that anyone can run the system without setup knowledge.
2. As an engineer, I want to pass the Feature Request as a CLI argument, so that I can try a new request without editing any file.
3. As an engineer, I want to pass the Feature Request as a file, so that I can keep a library of requests and rerun them.
4. As an engineer, I want to supply the Feature Request through an environment variable, so that the system can run in scripted or CI-like settings.
5. As an engineer, I want a clear precedence order between CLI argument, file and environment variable, so that I always know which request was used.
6. As an engineer, I want the System Context to be a separate replaceable document, so that the engine can be pointed at a different platform without code changes.
7. As an engineer, I want the three example requests from the brief shipped as presets, so that I can reproduce the reference scenarios immediately.
8. As an engineer, I want models, temperatures, the Round Ceiling, Stalemate sensitivity and Challenge limits in one configuration file, so that I can tune behaviour without code changes.
9. As an engineer, I want CLI flags to override individual configuration values (such as the Round Ceiling), so that I can experiment quickly.
10. As an engineer, I want a clear error when the API key is missing, so that I know exactly what to fix.
11. As an engineer, I want every run saved to its own folder with a trace and the Decision Document in both machine- and human-readable form, so that runs can be compared and shared.

### The Proposer

12. As a stakeholder, I want the Proposer's opening Proposal to surface the implicit Assumptions in my request, not restate it, so that hidden decisions become visible.
13. As a stakeholder, I want every Scope Item, Assumption and Success Criterion to be concrete enough to be wrong (naming a role, a data element, a threshold or a behaviour), so that the Critic has something real to challenge.
14. As a stakeholder, I want explicit out-of-scope items, so that I know what I will *not* get.
15. As a stakeholder, I want at least one measurable Success Criterion, so that the feature's success can be judged.
16. As a reviewer, I want the Proposer to answer every open Challenge with exactly one of defend, revise or concede, so that no objection is silently ignored.
17. As a reviewer, I want the Proposer to defend positions with concrete counter-arguments when a Challenge is not convincing, so that the agents don't simply agree with each other.
18. As a reviewer, I want every concession to name the specific argument that convinced the Proposer, so that changes of position are justified and auditable.
19. As a reviewer, I want concessions that name no convincing argument to be flagged in the trace, so that caving is visible rather than hidden.
20. As a reviewer, I want the Proposer to push back on scope creep by moving additions to out-of-scope, so that the Critic cannot inflate the feature indefinitely.
21. As a reviewer, I want the Proposer to be able to answer a gap Challenge by adding new Ledger Items linked to it, so that gaps can be filled, not only argued about.

### The Critic

22. As a reviewer, I want each Challenge to target a specific Ledger Item or a named gap, so that pushback is never generic.
23. As a reviewer, I want each Challenge to carry a concrete scenario set in the Government CRM (for example a delegate changing ministry mid-mission), so that objections are grounded in real failure modes.
24. As a reviewer, I want each Challenge to state what answer would resolve it, so that the Proposer knows what would satisfy it.
25. As a reviewer, I want each Challenge classified as a Blocking Challenge or a Minor Challenge, so that nitpicks cannot hold the Deliberation hostage.
26. As a reviewer, I want the Critic to give a verdict on every open Challenge each Round (resolve, maintain or escalate), so that the state of each objection is always explicit.
27. As a reviewer, I want a maintained Challenge to bring a new argument, not a repeated one, so that the debate moves forward.
28. As a stakeholder, I want the Critic to escalate policy decisions that agents cannot make (such as confidentiality rules) and name a deciding role, so that I know who has to answer.
29. As a reviewer, I want the Critic limited in how many new Challenges it can raise per Round, so that it cannot keep opening fronts forever.
30. As a reviewer, I want new Challenges from the late Rounds onward to be blocking and aimed only at what the Proposer just changed, so that the Deliberation converges.
31. As a reviewer, I want the Proposer and Critic to run on different model families by default, so that one model does not end up agreeing with itself.

### Termination

32. As a reviewer, I want the Critic's Satisfaction Signal to be rejected in Round 1, so that at least two Rounds of back-and-forth always happen.
33. As a reviewer, I want a Satisfaction Signal given while any Blocking Challenge is open to be rejected, so that the Critic cannot conclude by quietly dropping serious objections.
34. As a reviewer, I want every rejected Satisfaction Signal to be logged with its reasons, so that I can see the termination logic working.
35. As a stakeholder, I want Minor Challenges still open at a valid conclusion to be escalated automatically, so that nothing is lost when the Deliberation ends.
36. As a reviewer, I want two consecutive Rounds without any Ledger change to end the Deliberation as a Stalemate, so that repetitive loops stop for a principled reason.
37. As a stakeholder, I want Challenges still open at a Stalemate recorded as Contested Open Questions with both final positions, so that a real disagreement reaches me instead of being papered over.
38. As a reviewer, I want a configurable Round Ceiling that ends the Deliberation as a backstop, so that a run always terminates.
39. As a stakeholder, I want every Decision Document to state its Termination Reason and explain it, so that I know how far to trust the result.

### Scoring

40. As a reviewer, I want a Disagreement Score computed from the Ledger every Round, so that tension is measured and cannot be talked up or down.
41. As a reviewer, I want the change in Disagreement Score between Rounds, so that I can see whether the debate is converging.
42. As a reviewer, I want each agent to report its Confidence with a one-line reason every turn, so that the agents' own reading of the scope is visible.
43. As a reviewer, I want Rounds where an agent's Confidence contradicts the Ledger to be highlighted, so that over-confidence is surfaced explicitly.

### The Decision Document

44. As a stakeholder, I want an agreed scope that lists what is in and what is out, so that I know exactly what will be built.
45. As a stakeholder, I want each scope entry to show its provenance (when it was proposed, challenged, revised), so that I can trace why it looks the way it does.
46. As a stakeholder, I want every Assumption listed with its fate (accepted, upheld, revised, withdrawn, escalated or contested), so that I know which assumptions were tested and which went unquestioned.
47. As a stakeholder, I want a section listing what was rejected during the Deliberation, so that discarded ideas are recorded with the reason they were dropped.
48. As a stakeholder, I want the Success Criteria in their final form, so that I can judge the delivered feature.
49. As a stakeholder, I want Open Questions ordered with blocking ones first, each phrased for the person who must decide, with why it matters and a suggested deciding role, so that I can act on them right away.
50. As a stakeholder, I want two or three key tensions quoted from the real dialogue, so that the document captures actual disagreement rather than a generic summary.
51. As a stakeholder, I want a short summary paragraph at the top, so that I understand the outcome in seconds.
52. As a reviewer, I want the per-Round score trajectory in the document, so that how the Deliberation unfolded is visible without reading the trace.
53. As a stakeholder, I want token, cost and duration figures for the run, so that I can see the system is cheap to operate.
54. As a reviewer, I want every Open Question and every fate in the document to come from the Ledger rather than the Summarizer, so that the Summarizer cannot invent or drop decisions.

### Transparency and inspection

55. As a reviewer, I want each Round's exchange printed to the console as it happens, so that I can watch the Deliberation as it runs.
56. As a reviewer, I want a complete event trace saved for each run, so that every Deliberation can be inspected after the fact.
57. As a reviewer, I want all agent system prompts in a dedicated place, kept apart from orchestration logic, so that I can read them without digging through control flow.
58. As a reviewer, I want rule violations (an illegal action dropped, an unanswered Challenge, a weak concession) to be visible events, so that the system's enforcement can be seen and is never silent.
59. As an engineer, I want invalid agent output to be retried once with the validation error before the run aborts cleanly, so that transient model mistakes don't kill a run and real failures are reported clearly.

### Demo viewer

60. As a presenter, I want to start a live Deliberation from the browser by picking a preset or typing a request, so that I can open the interview with a real run.
61. As a presenter, I want to replay a committed golden run with no API key or network, so that the demo survives bad Wi-Fi or an API outage.
62. As a presenter, I want to step through a replay one event at a time with the keyboard, so that I can set the pace while I narrate.
63. As a presenter, I want an auto-play mode with adjustable speed, so that I can let a replay run on its own.
64. As a viewer, I want the Proposer's and Critic's turns in two clearly coloured columns grouped by Round, so that the debate is easy to follow on a projector.
65. As a viewer, I want a Ledger panel whose status chips update as I step through the Rounds, so that I can see items being revised, resolved or escalated.
66. As a viewer, I want a Disagreement Score chart, with both agents' Confidence plotted, that fills in Round by Round, so that convergence is visible at a glance.
67. As a viewer, I want rejected Satisfaction Signals and rule violations highlighted inline, so that the termination logic is visible during the demo.
68. As a viewer, I want a termination banner explaining why the Deliberation ended, so that the conclusion is unambiguous.
69. As a viewer, I want a tab showing the rendered Decision Document, so that the final output can be presented in the same place.
70. As a presenter, I want a collapsible panel with tokens, latency and cost per turn and in total, so that I can talk about efficiency.
71. As a presenter, I want a failed live call shown as a clean error card, so that a failure on stage looks controlled.
72. As a presenter, I want the viewer to load nothing from the internet, so that it works offline and has no third-party dependencies.
73. As a presenter, I want the live view and the replay view to be the same rendering of the same events, so that what I replay is exactly what a live run produces.

### Maintainability and review

74. As an engineer extending the system, I want the termination, Ledger and scoring rules to live in a pure layer with no I/O, so that I can understand and test them in isolation.
75. As an engineer extending the system, I want the LLM provider behind a single port, so that switching or adding a provider touches one adapter.
76. As an engineer extending the system, I want event consumers to be pluggable sinks, so that I can add a new output (for example a chat notification) without touching the orchestration.
77. As a reviewer, I want the layer dependency rule enforced by tooling, so that the architecture can't erode unnoticed.
78. As a reviewer, I want a README with setup steps, a three-command quickstart and a guide to reading a trace, so that I can evaluate the system on my own.
79. As a reviewer, I want a DECISIONS document explaining the prompt design, the termination strategy and the alternatives considered, and what would be done with more time, so that I can judge the reasoning behind the build.
80. As a presenter, I want a five-minute demo script with the key moments to pause on and likely interviewer questions, so that I can present with confidence.
81. As a reviewer, I want a domain glossary and ADRs, so that the vocabulary and the hard-to-reverse decisions are documented.
82. As a reviewer, I want committed golden runs for all three example requests, so that the system's behaviour can be judged without running it.

## Implementation Decisions

**Stack and architecture**
- Python 3.12, managed with uv, so the system runs with a single command. Pydantic is used for every schema. OpenRouter is the single LLM gateway, through its OpenAI-compatible API (ADR 0003). FastAPI and uvicorn are used only by the demo server. YAML is used for configuration.
- No agent framework: the orchestration loop is written by hand and explicit (ADR 0001).
- Layered, ports-and-adapters architecture with dependencies pointing inward only:
  - **Domain** (pure, no I/O): the Ledger and its rules, turn schemas, termination policy, scoring, Decision Document assembly, and event types.
  - **Application**: the ports (LLM client, event sink, prompt repository), Agent roles, briefings (what each agent sees), and the deliberation service that runs the loop.
  - **Infrastructure**: the OpenRouter adapter, the prompt-file loader, settings and `.env` loading, request and preset loading, the Markdown renderer, and the event sinks (console, JSON-lines trace, live event log).
  - **Interfaces**: the CLI (`run` and `serve`), the HTTP demo server, and the composition root that wires everything together.
- Architecture contracts are enforced by import-linter: the layer order, and a ban on the domain and application layers importing I/O frameworks.

**Protocol: the Ledger (ADR 0002)**
- Every agent turn is a forced tool call. Its arguments must validate against that role's schema; the tool schemas are generated from the Pydantic models, with references inlined so every provider behind OpenRouter accepts them.
- ID prefixes: in-scope items `S`, out-of-scope items `X`, Assumptions `A`, Success Criteria `SC`, Challenges `C`. The orchestrator assigns IDs; agents never invent them.
- A Proposer turn contains: a response to each open Challenge (defend, revise or concede, optionally naming an item, a replacement wording and an argument), new items (each optionally linked to the Challenge it answers), a message, and Confidence with a reason.
- A Critic turn contains: a verdict on each open Challenge (resolve, maintain or escalate, with a note and, for escalations, a deciding role), new Challenges (target or gap, severity, the challenge, a scenario, a resolution hint), a message, the Satisfaction Signal, and Confidence with a reason.
- The Summarizer's output contains: a summary paragraph, up to three key tensions, and draft Open Questions keyed by Challenge ID.
- Ownership: Proposal items change only through Proposer turns, Challenges only through Critic turns. Any illegal action (unknown ID, a closed Challenge, a revision with no actual change) is dropped and reported as a rule violation. Unanswered Challenges and weak concessions (fewer than about eight words) are applied but flagged.
- Item lifecycle: proposed → defended / revised (same ID, revision history kept) / withdrawn. Challenge lifecycle: open → resolved / escalated, or contested when the Deliberation closes without a valid signal.
- Final fate of each item, in order of precedence: withdrawn, contested, escalated, revised, upheld, accepted.

**Round and termination**
- A Round is one Proposer turn followed by one Critic turn; the opening Proposal is the Proposer's turn in Round 1.
- After every Round the policy checks, in order:
  1. **Satisfied**: the Satisfaction Signal is valid only from the minimum Round (default 2) onward, with no Blocking Challenge open. Remaining Minor Challenges are then escalated automatically.
  2. **Stalemate**: the set number of consecutive quiet Rounds (default 2). A Round is quiet when it makes no substantive Ledger change: no new item, revision, concession, new Challenge, resolution or escalation. Defending and maintaining don't count as changes.
  3. **Ceiling**: the maximum Round (default 6) has been reached.
- A rejected Satisfaction Signal emits its own event with its reasons, and the Deliberation continues.
- When a Deliberation ends by Stalemate or Ceiling, every open Challenge becomes Contested.
- Convergence rules: at most 3 new Challenges per Round. From the late Round onward (default 3), a new Challenge must be blocking and must target an item changed in that Round.

**Agent context**
- The Proposer and Critic each see: the System Context, the Feature Request, the current Ledger (rendered compactly), and the other agent's latest turn. The Critic also sees that Round's rules (limits, whether the signal is allowed yet, and which Challenges need verdicts).
- The Summarizer sees the full transcript, the final Ledger and the Termination Reason. It runs at temperature 0.
- System prompts are static Markdown documents, one per role, held separately from the code. Only factual, per-Round data goes into the briefings.
- Personas: the Proposer is a delivery-accountable product architect who owns the scope and bears the cost of scope creep. The Critic is a governance and risk architect who argues through concrete CRM scenarios: diplomatic confidentiality, visibility across project teams, contact lifecycle, about 100 countries with relationships that are dormant by design, and false positives.
- Default models: Proposer and Summarizer `anthropic/claude-haiku-5.5`, Critic `openai/gpt-4.1-mini` (both confirmed in the OpenRouter catalogue to support tool calling). Every model can be changed in configuration.

**Retries and failures**
- Invalid output is re-asked once, with the invalid arguments and the validation errors included. A second failure aborts the run cleanly with a run-failed event.
- A valid turn that leaves out every action it owes (an opening Proposal with no items, an opening review with no Challenges, no response or no verdict on the open Challenges) is re-asked once, naming what it owes. The turn is then accepted either way, and the Ledger flags what it left unanswered.
- The OpenRouter adapter only routes to providers that support the requested parameters, and reads token and cost usage from the response.

**Scoring**
- Disagreement Score = 2 × open Blocking Challenges + 1 × open Minor Challenges, calculated at the end of each Round, with the change from the previous Round (none in Round 1).
- Confidence gaps are flagged when the Critic's Confidence is ≥ 0.75 while a Blocking Challenge is open, or the Proposer's Confidence is ≥ 0.75 while two or more Blocking Challenges are open.

**Decision Document**
- Assembled deterministically from the Ledger and scores, with the Summarizer adding only prose. Sections: header (request, Termination Reason and explanation, number of Rounds), summary, scope in and out with provenance, assumptions with fates, success criteria, rejected items, Open Questions (blocking first; escalated or contested; suggested deciding role, preferring the one the Critic named; both positions for contested ones), key tensions, trajectory, confidence gaps, run stats.
- Saved as validated JSON and as Markdown rendered from it.

**Event stream**
- The event types are: deliberation started, turn completed (with the Ledger snapshot and usage), rule violation, Round scored, signal rejected, terminated, decision ready, and run failed.
- The deliberation service only emits events. Three sinks consume them: the console printer, the JSON-lines trace file, and a live event log for the web stream. A replay is the viewer reading the trace file.

**HTTP demo server (API contract)**
- Status: whether live runs are available (an API key is present), which models are configured, and the named model sets (such as free and paid) a live run may choose instead.
- Presets: the shipped example requests.
- Runs list: golden runs and local runs, with request, Termination Reason and number of Rounds.
- A run's trace: the full event list.
- Start a run: accepts a Feature Request and, optionally, a model set; returns a run ID; the run happens in the background.
- A run's live stream: a server-sent event stream that replays earlier events to late subscribers and closes on the decision or on failure.
- Run IDs are validated against a strict pattern so they can't be used for path traversal.
- The viewer is served as static files: plain HTML, CSS and JavaScript in a few small modules (pure view models apart from the DOM code), a hand-drawn SVG chart, no build step and no CDN.

## Testing Decisions

- **What makes a good test:** it checks behaviour you can see from outside (emitted events, the Decision Document, HTTP responses), never internal structure. A refactor that keeps behaviour the same must not break any test.
- **Main seam: the LLM port.** A scripted fake LLM client returns canned tool-call arguments in order. The deliberation service runs end to end against it, with a sink that records events. There is one script per path:
  - a valid Satisfaction Signal;
  - a signal rejected in Round 1;
  - a signal rejected because Blocking Challenges are open;
  - a Stalemate;
  - the Round Ceiling;
  - an invalid-output retry that recovers;
  - an invalid-output retry that aborts.

  Tests check the event sequence, the Termination Reason, the Challenges that were moved to escalated or contested, item fates, provenance, Open Questions and the score trajectory.
- **The same seam over HTTP:** the demo server is built with the scripted fake LLM injected. Tests cover the status, presets, runs list and trace endpoints; starting a run; the live stream delivering the same events as the trace; and rejection of malformed run IDs.
- **Domain functions, called directly**, only for edge cases that would need awkward scripts through the service: the per-Round Challenge limit, late-Round rules, a revision with no change, a concession on a gap, unanswered-Challenge flags, the fate precedence, the score and its change, confidence gaps, and the policy's ordering and validation.
- **Not tested:** prompt wording and real model behaviour. The committed golden runs are the evidence for those.
- **Prior art:** none, as the codebase is new. The scripted-fake-LLM pattern becomes the reference for future tests.
- CI runs lint, type checks (strict on domain and application), the import-linter contracts and the tests. Tests never need an API key or network access.

## Out of Scope

- Any change to the Government CRM itself; the engine only reasons *about* requests written against it.
- Real CRM data. Inputs are Feature Requests and the System Context, never contact records.
- Persisting runs anywhere other than the local file system; accounts, authentication or multi-user use of the demo server.
- Any LLM provider other than through OpenRouter, and a fallback to JSON-schema response format (only noted as a possible future change in the adapter).
- More than three agent roles, human-in-the-loop interruption during a Deliberation, and resuming a stopped run.
- A frontend framework, build pipeline, CDN assets or Docker image.
- Pre-commit hooks.
- Automated evaluation of prompt quality.

## Further Notes

- The task brief recommends a focused solution, roughly 300 lines. The engine (domain plus application) is kept to about 400 lines; the adapters and the demo layer are deliberately separate on top of it.
- Golden runs must be real outputs generated with an OpenRouter key, never hand-written. They are curated, committed, and double as the "sample run output" deliverable.
- The DECISIONS document is drafted in full but must be reviewed and reworded by the candidate, because the interviewer will question it.
- Prompts get strong first drafts but are expected to be refined against real runs. The main risks to watch for are a Proposer that concedes too easily and a Critic whose challenges are generic.
- Open interpretation to record in DECISIONS: "satisfied" is read as "no Blocking Challenge open". Minor Challenges are allowed to pass to humans rather than block the conclusion.
