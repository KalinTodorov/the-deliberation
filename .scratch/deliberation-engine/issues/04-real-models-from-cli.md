# 04: Real model calls through OpenRouter from the CLI

**What to build:** An engineer runs one command from the CLI and a real Deliberation happens through OpenRouter, using the models set per role in configuration. The Feature Request comes from a CLI argument, a request file or an environment variable, in that order of precedence. The System Context, models, temperatures and termination and challenge settings all come from the configuration file, and CLI flags can override individual values. Simple placeholder prompts are enough here; the prompt craft is ticket 05 (ADR 0003).

**Blocked by:** 02

**Status:** done

- [x] The OpenRouter adapter forces the tool call, routes only to providers that support the required parameters, and reports tokens, cost and latency
- [x] Settings load from the configuration file, with the API key taken from the environment or a `.env` file
- [x] The request is taken from the argument, then the file, then the environment variable; a request file's heading line is ignored
- [x] A missing API key or a missing request gives a clear, actionable error
- [x] A real run of the "goes cold" request completes and writes its run folder

**Notes:** Runs on free OpenRouter test models (`:free` Nemotron models in `config/engine.yaml`); the SPEC's paid defaults are a config change away. The real run (2026-12-02) ended satisfied in Round 3 after 7 calls, at $0.00.
