# Decisions

## 1. Technology

### Considered

- **LangChain** – the system does not need complex logic or many external tools. Overkill.
- **T3 stack (Next.js + TypeScript)** – best suited to full application stacks. Overkill and too heavy.

### Used

- **Python** – the strongest ecosystem for agentic systems.
- **OpenRouter** – 1,000 free LLM requests per day on free models, plus access to many models.
- **JS, HTML, CSS** – a lightweight frontend for clearer presentation and debugging.

### Libraries

- **httpx** – to connect to OpenRouter
- **pyyaml** – for model configuration (temperature, round ceiling, Challenge limits)
- **pydantic** – to structure and validate the LLMs' output

## 2. How does the project work?

This project makes two AI agents debate a software proposal, and a third agent, the Summarizer, writes up the outcome.

- The Proposer suggests what to build ("let's add a CRM alert feature").
- The Critic pokes holes in it ("what happens if the alert fires twice?").

They go back and forth in rounds. Every objection the Critic raises is called a Challenge, and it is written down in a shared notebook called the Ledger, which tracks the discussion.

A Challenge is either:

- **Blocking** – a serious objection: "This could lose customer data." The debate can't finish while one of these is unanswered.
- **Minor** – a smaller concern: "The button label is confusing."

Each one is either open (nobody has dealt with it yet) or closed (resolved, withdrawn, etc.). The Critic can raise at most 5 Challenges per round.

A debate runs for a minimum of 3 rounds.

The system context for the agents is a government CRM.

## 3. Debate flow

1. The Proposer writes the plan: in-scope items, out-of-scope exclusions and assumptions.
2. The Critic attacks the weak points with Challenges, marking the serious ones as blocking.
3. The Proposer must answer each one: defend it, revise it, or concede (withdraw the item).
4. The Critic then resolves the Challenge, keeps it open, or escalates it.
5. The debate can only end when no blocking Challenge is left open – everything is settled.

## 4. Scoring

At the end of every round, after both agents have spoken, the system looks at the Ledger and does simple arithmetic:

```
score = (blocking objections × 2) + (minor objections × 1)
```

The Ledger records the score, so the disagreement score is not subjective.

## 5. Termination logic

There are three ways the debate can end:

- **Happy ending** – the Critic is satisfied.
- **Stalemate** – the Ledger does not change for two consecutive rounds.
- **Timeout** – the round ceiling (10) is reached.

## 6. How is each agent instructed?

The Proposer and the Critic run at temperature 0.7, which gave the best results in testing.

The Proposer and the Critic must use different models; otherwise they might share the same blind spots.

- **The Proposer** – a delivery-accountable product architect: the person who will actually have to build and maintain the feature.
- **The Critic** – a governance and risk architect: grounded, and pushed to escalate to policy.
- **The Summarizer** – must narrate the agreement truthfully; it is judged on fidelity, not fluency.
- **The Eval** – an impartial examiner who never saw the debate and measures what the decision document gives its reader. It grades against a fixed answer key that it was given but the agents never saw. Its purpose is to grade the debate.

## 7. Cost per run

One debate of around 3–6 rounds costs about $0.02–0.03 (DeepSeek V4.1 Flash). The nine sample runs ranged from $0.008 to $0.053.

## 8. Eval

The debates are graded against predefined criteria for each question.

Debate quality across all 9 runs: 67 Challenges (18 blocking). 57 were resolved and 10 escalated to a named role, with none left contested or open. The Proposer revised 41 times, defended 28 times and conceded 3 times. There were 10 rule violations: 7 unanswered Challenges and 3 late Challenges that the engine dropped.

The one weak spot: in executive-overview, the agents decided for themselves what "performance" means, and the document names no executive who can change that.

## 9. Limitations

1. "Satisfied" and Confidence are still self-reported by the agents.
2. The design is simple: each agent makes one statement per turn.
3. The Eval strategy is unfinished (an LLM marks the debate).
4. Many other personas are possible.

## 10. How to start the project

```
git clone https://github.com/KalinTodorov/the-deliberation.git
cd the-deliberation
uv sync --all-extras
uv run deliberation serve
```

Then open http://127.0.0.1:8000. The sample runs replay without an API key.

For live debates, copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` (or export it), then:

```
uv run deliberation run --request-file inputs/goes-cold.md
```

A live debate calls real models, so it needs an [OpenRouter API key](https://openrouter.ai/keys). Grading a run and the Eval need it too.
