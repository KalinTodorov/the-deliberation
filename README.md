# The Deliberation Engine

A two-agent system that turns a vague **Feature Request** into a structured
**Decision Document** through an adversarial, multi-round **Deliberation**
between a **Proposer** and a **Critic**, communicating through a shared
**Ledger** of identified items.

See [`docs/SPEC.md`](docs/SPEC.md) for the full specification,
[`GLOSSARY.md`](GLOSSARY.md) for the vocabulary and [`docs/adr/`](docs/adr) for
the architectural decisions.

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12.

```bash
uv sync --all-extras
```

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

## A run folder

Each run gets its own folder containing:

- `trace.jsonl`: every event, one JSON object per line
- `decision.json`: the validated Decision Document
- `decision.md`: the same document rendered as Markdown
