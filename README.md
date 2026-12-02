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
