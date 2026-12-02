# Architecture

How the Deliberation Engine is put together. Terms follow
[`GLOSSARY.md`](../GLOSSARY.md); the reasons behind the shape are in
[`DECISIONS.md`](../DECISIONS.md) and the [ADRs](adr/).

## Components

Four layers, ports and adapters. Each box is a package in `src/deliberation/`,
with its modules inside.

```
 ┌─ interfaces ──────────────────────────────────────────────────────────────┐
 │  cli.py (run, serve, eval)  server.py (HTTP API, SSE)  viewer/ (HTML, JS) │
 │  composition.py — wires the services to their sinks; cli and server build │
 │  the adapters from config and pass them in                                │
 └───────────────────────────────────┬───────────────────────────────────────┘
                                     │ builds
 ┌─ infrastructure ──────────────────▼───────────────────────────────────────┐
 │  openrouter.py ··· LlmClient       inputs.py ··· PromptRepository         │
 │  console.py, run_folder.py, live_log.py ··· EventSink                     │
 │  settings.py (YAML, .env)          markdown.py (Decision Document → .md)  │
 │  expectations.py (docs/example-requests.md)  eval_report.py (Eval report) │
 │  errors.py (SetupError: what the engineer must fix before a run)          │
 └───────────────────────────────────┬───────────────────────────────────────┘
                                     │ implements ports
 ┌─ application ─────────────────────▼───────────────────────────────────────┐
 │  service.py   the Deliberation loop: ask, apply, score, decide            │
 │  evaluation.py the Eval: grade finished Decision Documents                │
 │  briefings.py what each role sees in a Round                              │
 │  ports.py     LlmClient, EventSink, PromptRepository                      │
 │  config.py    models, termination and Challenge rules                     │
 └───────────────────────────────────┬───────────────────────────────────────┘
                                     │ calls
 ┌─ domain (pure, no I/O) ───────────▼───────────────────────────────────────┐
 │  turns.py    the role schemas       ledger.py   items, Challenges, fates  │
 │  rules.py    Challenge admission    termination.py  the three endings     │
 │  scoring.py  Disagreement Score     decision.py     Decision Document     │
 │  events.py   the event types        evaluation.py   verdicts and totals   │
 └───────────────────────────────────────────────────────────────────────────┘

 outside the code:  prompts/*.md (one system prompt per role)
                    config/*.yaml, config/system_context.md
                    inputs/*.md (Feature Requests)    runs/ (run folders)
                    docs/example-requests.md (the Eval's yardstick)    evals/ (reports)
```

## The dependency rule

Dependencies point inward only: interfaces → infrastructure → application →
domain. A layer may import any layer below it, never one above. The domain
does no I/O, and the application reaches the outside world only through its
ports, so the whole engine runs against a scripted fake LLM in tests.

Two [import-linter](../.importlinter) contracts enforce this in CI
(`uv run lint-imports`):

| Contract | Rule |
| --- | --- |
| Layer order | `interfaces` → `infrastructure` → `application` → `domain`, never upward |
| No I/O in the core | `domain` and `application` may not import `httpx`, `requests`, `fastapi`, `uvicorn` or `yaml` |

## The event flow

One Deliberation, as `DeliberationService.run` executes it:

```
 deliberation_started
 for each Round, from 1 to the Round Ceiling:
   Proposer ── briefing ──▶ LlmClient ──▶ ProposerTurn ──▶ Ledger.apply_proposer_turn
       rule_violation*
       turn_completed            (with a Ledger snapshot and usage)
   Critic   ── briefing ──▶ LlmClient ──▶ CriticTurn ──▶ apply verdicts, admit Challenges
       rule_violation*
       turn_completed
   signal_rejected?              (a signal before the minimum Round, or with Blocking open)
   round_scored                  (Disagreement Score, change, Confidence gaps)
   decide_termination: satisfied → stalemate → ceiling, or next Round
 terminated                      (satisfied: open Minor escalated; otherwise open → Contested)
 Summarizer ── transcript + Ledger ──▶ SummarizerOutput (prose only)
 decision_ready                  (assembled from the Ledger, scores and the prose)
```

`*` repeats once per violation; `?` appears at most once a Round. Every call
to a role goes through `DeliberationService._ask`, which re-asks once, before any
event, for output that fails its schema (a second failure ends the stream on
`run_failed` instead of `decision_ready`) and for a turn that leaves out every
action it owes (the second answer is then accepted, and the Ledger flags what
it left unanswered).

The service only emits events. Sinks decide what to do with them:

```
                         ┌──▶ TraceSink      runs/<id>/trace.jsonl
 DeliberationService ────┼──▶ DecisionSink   runs/<id>/decision.json, decision.md
   (emits events)        ├──▶ ConsoleSink    the terminal
                         └──▶ LiveEventLog   (server only) ──▶ /api/runs/<id>/stream
```

A replay is the viewer reading `trace.jsonl` through `/api/runs/<id>/trace`. A
live run is the same events arriving through the SSE stream. The viewer renders
both with one timeline, so a live run and its replay show the same thing.

## Where to change what

| To change | Edit |
| --- | --- |
| How an agent behaves | `prompts/<role>.md` |
| What an agent sees each Round | `application/briefings.py` |
| Models, temperatures, termination and Challenge limits | `config/engine.yaml`, or `--set` for one run |
| What may end a Deliberation | `domain/termination.py` |
| Which new Challenges are admitted | `domain/rules.py` (one function per rule) |
| What the Decision Document contains | `domain/decision.py`, rendered by `infrastructure/markdown.py` |
| A new model gateway | a new `LlmClient` adapter, wired in `interfaces/composition.py` |
| A new output (a file, a webhook) | a new `EventSink`, passed to the service |
| How the Grader judges a run | `prompts/grader.md`; its model under `grader:` in `config/engine.yaml` |
| What a request should bring out | its section in `docs/example-requests.md` |
