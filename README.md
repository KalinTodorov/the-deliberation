# The Deliberation Engine

A two-agent system that turns a vague **Feature Request** into a structured
**Decision Document** through an adversarial, multi-round **Deliberation**
between a **Proposer** and a **Critic**, communicating through a shared
**Ledger** of identified items.

Built against the client's original assessment brief, kept verbatim with the
project. See [`GLOSSARY.md`](GLOSSARY.md) for the vocabulary and
[`DECISIONS.md`](DECISIONS.md) for why the system is built this way.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12.

**Replay a sample run — no API key, no network needed:**

```bash
uv sync --all-extras
uv run deliberation serve
```

Then open http://127.0.0.1:8000 in your browser. Pick a sample run from the
picker: the finished debate, the full Disagreement Score chart and the final
Ledger appear at once. `D` shows its Decision Document.
The nine sample runs are real, unedited runs, one for each example request,
committed in `runs/samples/` with their grades.

**Run a live Deliberation:**

```bash
uv sync --all-extras
cp .env.example .env    # Windows: copy .env.example .env — then set OPENROUTER_API_KEY
uv run deliberation run --request-file inputs/goes-cold.md
```

## Running a Deliberation

Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` (or export it), then:

```bash
uv run deliberation run --request-file inputs/goes-cold.md
uv run deliberation run "The CRM should alert us when our relationship with a country goes cold."
```

The Feature Request is taken from the argument, then `--request-file` (a
leading Markdown heading is ignored), then the `DELIBERATION_REQUEST`
environment variable. `inputs/` holds 9 example requests: the three from
the brief and 6 more against the same System Context
([`config/example-requests.md`](config/example-requests.md)
lists each with the ambiguity it hides and the question it should raise).

Everything else comes from `config/engine.yaml`: the System Context document,
the prompts folder, each role's model and temperature, and the termination and
Challenge rules. Any value can be overridden for one run:

```bash
uv run deliberation run --request-file inputs/goes-cold.md --round-ceiling 4 \
  --set critic.model=openai/gpt-4.1 --set critic.temperature=0.3
```

`config/engine.yaml` runs on free OpenRouter models (about 1,000 requests a
day, enough for a full Eval). `config/engine.strong.yaml` is the paid profile used to
tune the prompts: DeepSeek V4.1 Flash in every role, cheap enough for repeated
runs:

```bash
uv run deliberation run --config config/engine.strong.yaml --request-file inputs/goes-cold.md
```

All model calls go through OpenRouter (ADR 0003). Each call forces the role's
tool and is routed only to providers that support every parameter sent.

## The demo server

```bash
uv run deliberation serve            # http://127.0.0.1:8000, takes --config and --set too
```

Open http://127.0.0.1:8000 for the viewer: pick a run and see its current
state at once — a replay opens on the finished debate, with the Proposer's
turns in blue, the Critic's in amber, rule violations and rejected Satisfaction
Signals inline, and a banner for the Termination Reason. Beside the debate,
side panels show the state behind it: the full Disagreement Score chart with
both agents' Confidence, the final Ledger with a status chip on every item and
Challenge, and a collapsible table of tokens, latency and cost per turn. The
Decision Document tab renders the final document once the Deliberation has
ended. The Eval tab grades a finished run of one of the 9 example requests
against its Hidden Ambiguities, Target Question, Expected Owner and
Pitfalls, and shows its Debate Quality, as `deliberation eval`
does (see [The Eval](#the-eval)): **Grade this run** makes one Grader call,
and the grade, every verdict with the evidence it quotes, is kept in the run
folder as `grade.json` and shown again next time. A run of any other request,
or one with no Decision Document, cannot be graded and the tab says why. The
sample runs carry committed grades, which the viewer shows but never replaces;
without an API key the button is off and says so.

Turn cards are compact, so a whole debate fits in a screen or two. Each card
has a header line with the role, Round and Confidence, a message cut to two
lines, and one line per action (verb, Ledger ID, severity, target and text cut
short). Click a message to read it in full with the Confidence reason; click
again to collapse it. Click an action, or a row of the Ledger, to select its
Ledger ID: every action and Ledger row with that ID expands and is
highlighted, and the Ledger panel scrolls to the row. Only one ID is selected
at a time, and clicking it again clears the selection. Messages, actions and
Ledger rows are buttons, so `Tab` and `Enter` or `Space` work too.

![The viewer showing the "goes cold" sample run's current state: the finished
debate with the Proposer's card in blue and the Critic's in amber, the full
5 → 0 Disagreement Score chart, and the final Ledger with S1 marked
revised](assets/viewer-sample-run.png)

**Live run** (or `N`) starts a new Deliberation from the browser: choose the
free or the paid models, and the Proposer and Critic from that set's lists
(the sets are `model_sets` in `config/engine.yaml`; each list's first model is
the default), then pick one of the example requests or
type your own. Its events arrive in the same timeline a replay uses: the view
fills in as they arrive and keeps the newest turn in view, with a ● Live badge
in the header while the run streams. While an ID is selected or a turn is
expanded, new events keep them and the view stays where it is; clear the
selection and collapse the turns to follow the newest turn again. While an agent works, a placeholder card
says who is writing. A failure ends on an
error card, and the finished run is in the run picker at once, ready to replay.
Without `OPENROUTER_API_KEY` the dialog says live runs are off and why.

| Key | Does |
| --- | --- |
| `D` | the Decision Document tab, or back to the debate |
| `E` | the Eval tab, or back to the debate |
| `L` | show or hide the side panels |
| `N` | start a live run |

The viewer is plain HTML, CSS and JavaScript modules in
`src/deliberation/interfaces/viewer/`: no build step, and nothing loaded from
the internet.

Underneath it is a local HTTP API. Without an API key the server still starts:
live runs and grading are reported unavailable, and replays and kept grades
work.

| Endpoint | What it returns |
| --- | --- |
| `GET /api/status` | whether live runs are available, the configured models, and the model sets a live run may choose |
| `GET /api/presets` | the example requests in `inputs/` |
| `GET /api/runs` | sample runs (`runs/samples/`) then local runs, with Termination Reason, Rounds and outcome |
| `GET /api/runs/{id}/trace` | a run's full event list |
| `POST /api/runs` `{"request": "...", "model_set": "paid", "models": {"critic": "..."}}` | starts a run in the background (`model_set` is optional; without it, the configured models; `models` picks a Proposer or Critic from the set's lists, `422` for one not listed); `202` with its `run_id` |
| `GET /api/runs/{id}/grade` | whether the run can be graded (and why not), whether grading is available, the Grader model, and its kept grade if any |
| `POST /api/runs/{id}/grade` | grades the run with the Grader, keeps the grade in its run folder and returns it; `422` if it cannot be graded, `503` without an API key |
| `GET /api/runs/{id}/stream` | server-sent events: every earlier event, then the live ones; closes after `decision_ready` or `run_failed` |

A run started here writes the same run folder as the CLI. The live stream and
the trace come from the same events, so a live run and its replay are the same
data. Run IDs must match the folder-name pattern, so they can't reach outside
`runs/`.

## The Eval

`deliberation eval` measures the prompts instead of reading runs by eye. It
deliberates the 9 example requests anew, each into its normal run folder,
then the Grader grades each Decision Document against what
[`config/example-requests.md`](config/example-requests.md) says a good
Deliberation of that request should bring out:

```bash
uv run deliberation eval                                  # all 9, 4 at a time
uv run deliberation eval --only goes-cold right-contact   # some, by input file name
uv run deliberation eval --model-set paid --jobs 2        # a configured model set
uv run deliberation eval --set grader.temperature=0.2     # the usual overrides
uv run deliberation eval --grade 20261203-201141-the-crm-should-alert-us  # re-grade runs, no new debate
```

With no model set named, an Eval debates on the configured models, like
`deliberation run`. The terminal prints a line per request as it is graded.
Setup problems (no API key, an unknown request name, model set or run ID) stop
it with exit code 2 before any model is called.

The Grader is a fourth role in `config/engine.yaml` (`grader:`, DeepSeek V4.1
Flash at temperature 0) with its own prompt, `prompts/grader.md`. It sees the
Feature Request, the rendered Decision Document, the numbered Hidden
Ambiguities, the Target Question, its Expected Owner and the numbered
Pitfalls, never the transcript, and answers with a forced tool call that is
re-asked once if invalid. Debate Quality is not graded by a model: it is
counted from the run's events. It takes no part in the
debate (`DECISIONS.md` §2).

The report goes to its own folder, `evals/<date>-<time>/`, as `report.md` and
`report.json`. Read it from the top:

- **The headline**, e.g. `9/9 runs completed · 40/43 Hidden Ambiguities
  surfaced (3 partly, 0 missed) · 9/9 Target Questions reached · 0/18
  Pitfalls fallen into · 8/9 decisions owned`, then the Debate Quality of all
  runs together. A Hidden
  Ambiguity counts as surfaced wherever the document deals with it (scope,
  Assumptions, Success Criteria, rejected items or Open Questions); `partly`
  is a Hidden Ambiguity half raised. The Target Question is graded apart, reached or not.
  Runs that failed, and runs whose grading failed, are counted apart and never
  as missed.
- **A section per request**: its run ID (for an Eval run on this machine,
  open it in the viewer to see why it scored as it did), Termination Reason, Rounds, models, debate and grading
  cost and Debate Quality (how its Challenges ended, how the agents answered
  them, the rules they broke), then a table of each Hidden Ambiguity with its
  verdict, the evidence quoted from the document and a one-line reason, the
  Target Question, the owner verdict, and a table of each Pitfall: avoided, or
  fell in with the text that commits it.

Each request in `config/example-requests.md` sets these under its heading: the
Hidden Ambiguities as bullets, `**Question:**`, `**Owner:**`, then
`**Pitfalls:**` and their bullets. Owner and Pitfalls are optional; a request
without them is graded on coverage alone.

Local Eval reports are git-ignored. The one committed report is the baseline,
`evals/20261203-004806/`, run on the configured default models: **21/21 runs completed · 63/95 Hidden Ambiguities surfaced (25 partly, 7 missed) · 20/21 Target Questions reached**.
It cost $0.0218, all of it grading (the debates ran on free models). It
predates the Round 3 floor and the trim to 9 example requests. Its 21 run
folders were local runs and are not committed; the report, with every verdict
and its evidence, is the record.

## The agent prompts

Each role's behaviour lives in its own document in `prompts/`, readable without
the code: `proposer.md`, `critic.md` and `summarizer.md` state the role's
incentives, its quality bar and good and bad examples of a turn. The briefing
each call receives carries only that Round's facts (the Ledger, the open
Challenges, the other agent's latest turn); `tests/test_prompts.py` holds that
line.

## Quality gates

```bash
uv run ruff check .          # lint
uv run ruff format --check . # formatting
uv run mypy                  # type checks (strict on domain and application)
uv run lint-imports          # architecture contracts
uv run pytest                # tests (no API key or network needed)
```

The same gates run in CI on every push (`.github/workflows/ci.yml`).

## Tests

The main test seam is the LLM port: `tests/fakes.py` holds a scripted fake
LLM that returns canned tool-call arguments in order, and `tests/scripts.py`
holds one scripted conversation per path. The deliberation service runs end to
end against them and the tests check the emitted events and the Decision
Document.

`tests/test_termination_paths.py` runs one script for each way a Deliberation
can end: a signal rejected in Round 1, a signal rejected while Blocking
Challenges are open, a valid signal, a Stalemate, the Round Ceiling, an
invalid-output retry that recovers and one that aborts, and the re-ask of a
turn that leaves out every action it owes. Edge cases that would
need awkward scripts are tested directly against the domain functions
(`test_ledger.py`, `test_admission.py`, `test_scoring.py`,
`test_termination_policy.py`).

## A run folder

Each run gets its own folder containing:

- `trace.jsonl`: every event, one JSON object per line
- `decision.json`: the validated Decision Document
- `decision.md`: the same document rendered as Markdown

### Reading a trace

A trace is the Deliberation as a fixed sequence of events:

| Event | What it records |
| --- | --- |
| `deliberation_started` | the Feature Request, each role's model, the Round Ceiling |
| `turn_completed` | one agent turn: its message, Confidence and the reason for it, the actions it took, the **full Ledger after the turn**, and its tokens, cost and latency |
| `rule_violation` | an action the engine dropped or flagged — an unanswered Challenge, an illegal response, a revision that changes nothing, a Challenge not admitted — with a detail and the item's ID |
| `signal_rejected` | a Satisfaction Signal that did not count (given before Round 3, with a Blocking Challenge open, or alongside a new Challenge), with the reasons |
| `round_scored` | the Disagreement Score, its change from the previous Round, both Confidences and any Confidence gaps |
| `terminated` | the Termination Reason — `satisfied`, `stalemate` or `ceiling` — and an explanation of why it applies |
| `decision_ready` | the assembled Decision Document |
| `run_failed` | the error that ended the run; no Decision Document follows |

Because every `turn_completed` carries the whole Ledger, any single line is a
complete state of the debate: you can start reading a trace at any point. The
viewer renders this file as the run's current state — a replay shows the
finished run, a live run fills in as events arrive, and both show the same data.

### Reading a Decision Document

`decision.md` (or the viewer's Decision Document tab) always has the same
sections:

![The Decision Document tab at the end of the "goes cold" sample run: the
Termination Reason banner, the Summary, and the score chart showing the full
5 → 0 trajectory](assets/decision-document.png)

It reads as a Decision Record: what was decided first, the engine's own
record last. Only the title, summary, key decisions, quoted tensions,
delivery notes and question wording are the Summarizer's; every scope item,
fate, owner and outcome is assembled from the Ledger, so the Summarizer cannot
invent or drop a decision.

- **Header** — the agreed feature's title, the Feature Request, the outcome
  (agreed, or not and why, with the number of decisions left to a person),
  the number of Rounds and the size of the scope.
- **1. Executive summary** — at most 90 words, then three to five key
  decisions, each citing the Ledger IDs it rests on.
- **2. Decisions required** — the escalated and contested Challenges, each
  as the decision its owner must make, with the owner, the scenario that makes
  it matter and, when contested, both agents' positions.
- **3. Agreed scope** — in and out, each item with its history: the Round it
  was proposed, the Challenges against it and its revisions.
- **4. Assumptions** — each with its fate: accepted, revised or upheld after
  challenge, escalated, contested or withdrawn.
- **5. Success criteria** and **6. Rejected** items, with the Challenge that
  removed each.
- **7. Key tensions and how they ended** — the Critic's and the Proposer's own
  words, and the outcome from the Ledger (revised, defence accepted, conceded,
  escalated to its owner).
- **8. Notes for the delivery team** — residuals the Critic named without
  raising them as Challenges.
- **Appendix A** — how the Deliberation ended, the Disagreement Score and both
  Confidences per Round, and any Confidence gaps. **Appendix B** — models,
  tokens, cost and duration.
