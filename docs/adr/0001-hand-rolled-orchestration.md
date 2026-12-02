# Hand-rolled orchestration, no agent framework

The deliberation loop is a short, explicit Python loop over a thin `LLMClient` port instead of LangGraph, AutoGen or CrewAI. The parts of this system that matter (termination logic and prompt design) are exactly what those frameworks abstract away, and the loop itself is about 40 lines, so a framework would add dependencies and hide control flow without saving any code.
