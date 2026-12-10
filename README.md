# The Deliberation Engine

Two AI agents debate a vague **Feature Request** until it becomes a structured
**Decision Document**. A **Proposer** suggests what to build, a **Critic** pokes
holes in it, and every objection is written down in a shared **Ledger**. The
engine, not the agents, decides when the debate is over.

![The viewer on the "reduce manual data entry" sample run: a Mistral Proposer
against a DeepSeek Critic over 5 Rounds, the Disagreement Score falling
7 → 6 → 4 → 3 → 0, and the final Ledger with its revised
items](assets/viewer-sample-run.png)

See [`DECISIONS.md`](DECISIONS.md) for why it is built this way,
[`GLOSSARY.md`](GLOSSARY.md) for the vocabulary, and
[`TUNING-LOG.md`](TUNING-LOG.md) for what each prompt change did on real runs.

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12.

**Replay a sample run (no API key or network needed):**

```bash
git clone https://github.com/KalinTodorov/the-deliberation.git
cd the-deliberation
uv sync --all-extras
uv run deliberation serve
```

Then open http://127.0.0.1:8000 and pick a run. The nine sample runs in
`runs/samples/` are real, unedited debates, one for each example request,
each with its grade.

**Run a live Deliberation (needs an OpenRouter API key):**

A live debate calls real models, so it needs an
[OpenRouter API key](https://openrouter.ai/keys); a free account is enough for
the default free models. Grading a run and the Eval need the key too. Without
it, only the sample runs can be replayed.

For live debates, copy `.env.example` to `.env` and set `OPENROUTER_API_KEY`
(or export it), then:

```bash
uv run deliberation run --request-file inputs/goes-cold.md
uv run deliberation run "The CRM should alert us when our relationship with a country goes cold."
```

Or start `uv run deliberation serve` and press **Live run** (`N`) in the
viewer. The key is read when the server starts, so restart it after setting
the key. `inputs/` holds 9 example requests
against a government CRM; [`config/example-requests.md`](config/example-requests.md)
lists the ambiguity each one hides.

## How it works

1. The **Proposer** writes the plan: in-scope items, out-of-scope exclusions
   and assumptions.
2. The **Critic** attacks the weak points with Challenges, at most 5 per
   round, and marks the serious ones as **blocking** ("this could lose
   customer data") or **minor** ("the button label is confusing").
3. The Proposer must answer each one: defend it, revise it, or concede.
4. The Critic then resolves the Challenge, keeps it open, or escalates it to a
   named owner.
5. After every round the engine scores the Ledger:
   `score = (blocking × 2) + (minor × 1)`. The score is counted, not
   judged by a model.

The debate ends in one of three ways:

- **Satisfied**: the Critic signals satisfaction from Round 3 onwards, with no
  blocking Challenge open and no new Challenge raised in that turn. The engine
  checks the signal against the Ledger and rejects it otherwise. Any minor
  Challenge still open is escalated to a human.
- **Stalemate**: the Ledger does not change for two consecutive rounds.
- **Timeout**: the round ceiling (10) is reached.

The engine checks these in that order after every round. On a stalemate or a
timeout, every Challenge still open is recorded as a contested Open Question.

A third agent, the **Summarizer**, then writes up the outcome. It only writes
the prose: every scope item, owner and outcome is assembled from the Ledger, so
it cannot invent or drop a decision.

![One Round of the engine: the Proposer's turn applied to the Ledger, the
Critic's verdicts and new Challenges admitted, the engine's checks, and on an
ending the Ledger closed, the Summarizer's prose and the Decision Document
assembled](assets/logic-diagram.png)

### The agents

| Role | Persona |
| --- | --- |
| Proposer | A delivery-accountable product architect: the person who will have to build and maintain the feature. |
| Critic | A governance and risk architect: grounded, and pushed to escalate to policy. |
| Summarizer | Narrates the agreement truthfully; judged on fidelity, not fluency. |
| Grader | An impartial examiner that never sees the debate, only the Decision Document and an answer key the agents never saw. |

The Proposer and Critic run at temperature 0.7 on different models, so they
don't share the same blind spots. Each role's prompt lives in `prompts/`,
readable without the code.

## Architecture

![Four layers with one import rule: interfaces use application, application
uses domain, and infrastructure plugs into the application's
ports](assets/software-architecture.png)

The domain layer holds the rules (Ledger, admission limits, scoring,
termination) as pure Python with no I/O. Every agent reply is a forced tool
call validated by pydantic; an invalid reply is re-asked. All model calls go
through OpenRouter. The viewer is plain HTML, CSS and JavaScript: no build
step, and nothing loaded from the internet.

| Choice | Why |
| --- | --- |
| Python | The strongest ecosystem for agentic systems. |
| OpenRouter | 1,000 free requests a day on free models, plus access to many models. |
| httpx, pyyaml, pydantic | The engine's only libraries: the HTTP client, the config file, and validating the models' output. FastAPI and uvicorn serve the viewer. |
| No LangChain or T3 stack | No complex chains or many external tools are needed; both would be overkill. |

Dependencies point inward only. Two [import-linter](.importlinter) contracts
enforce this in CI (`uv run lint-imports`):

| Contract | Rule |
| --- | --- |
| Layer order | `interfaces` → `infrastructure` → `application` → `domain`, never upward |
| No I/O in the core | `domain` and `application` may not import `httpx`, `requests`, `fastapi`, `uvicorn` or `yaml` |

The service only emits events, and sinks decide what to do with them:

```
                         ┌──▶ TraceSink      runs/<id>/trace.jsonl
 DeliberationService ────┼──▶ DecisionSink   runs/<id>/decision.json, decision.md
   (emits events)        ├──▶ ConsoleSink    the terminal
                         └──▶ LiveEventLog   (server only) ──▶ /api/runs/<id>/stream
```

A replay is the viewer reading `trace.jsonl`. A live run is the same events
arriving over server-sent events. The viewer renders both with one timeline,
so a live run and its replay look the same.

### Where to change what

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
| How the Grader judges a run | `prompts/grader.md` |
| What a request should bring out | its section in `config/example-requests.md` |

## The viewer

![The Decision Document tab for the same run: title, outcome, the executive
summary and the key decisions, each citing the Ledger IDs it rests
on](assets/decision-document.png)

The **Debate** tab shows every turn, with the Proposer in blue and the Critic
in amber. Click an action or a Ledger row to highlight that ID everywhere. The
**Decision Document** tab renders the final document. The **Eval** tab shows
how the run was graded.

| Key | Does |
| --- | --- |
| `D` | Decision Document tab, or back to the debate |
| `E` | Eval tab, or back to the debate |
| `L` | show or hide the side panels |
| `N` | start a live run |

## The Eval

```bash
uv run deliberation eval                                  # all 9 example requests
uv run deliberation eval --only goes-cold right-contact   # some of them
```

The Eval debates the example requests from scratch. The Grader then marks each
Decision Document against what [`config/example-requests.md`](config/example-requests.md)
says a good debate should bring out: the Hidden Ambiguities, the Target
Question, who should own the decision, and the Pitfalls to avoid. Debate
Quality is counted from the run's events, not graded by a model.

![The Eval tab for the same run: 4/4 Hidden Ambiguities surfaced, the Target
Question reached, no Pitfalls, and its Debate Quality](assets/eval-tab.png)

On the 9 sample runs: **40/43 Hidden Ambiguities surfaced (3 partly, 0
missed) · 9/9 Target Questions reached · 0/18 Pitfalls fallen into · 8/9
decisions owned**. Across those runs the Critic raised 67 Challenges (18
blocking): 57 were resolved and 10 escalated to a named role, with none left
contested or open.

A debate of 3–6 rounds costs about $0.02–0.03 on DeepSeek V4.1 Flash (the nine
sample runs ranged from $0.008 to $0.053; each Decision Document records its
own cost).

## Limitations

- "Satisfied" and Confidence are still self-reported by the agents.
- The design is simple: each agent makes one statement per turn.
- The Eval relies on an LLM to mark the debate.
- Many other personas are possible.

## Quality gates

```bash
uv run ruff check .          # lint
uv run ruff format --check . # formatting
uv run mypy                  # strict type checks
uv run lint-imports          # architecture contracts
uv run pytest                # tests, no API key or network needed
```

The same checks run in CI on every push. The tests drive the whole engine with
a scripted fake LLM, one script for each way a debate can end.
