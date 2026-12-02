# OpenRouter as the single LLM gateway

All model calls go through OpenRouter's OpenAI-compatible API, behind one `LlmClient` adapter. One key and one integration give access to every model family, so each role's model is a config value. That makes it cheap to try, say, a Critic from a different model family than the Proposer, which reduces a model agreeing with itself. The cost is a dependency on a third-party router, and structured-output support that varies by underlying provider, which must be handled explicitly.

## Considered Options

- **Anthropic SDK directly**: native tool use and the most predictable structured output, but tied to one model family, which makes cross-model experiments a code change.
