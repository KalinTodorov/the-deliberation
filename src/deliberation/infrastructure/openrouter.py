"""The OpenRouter adapter: the one implementation of the LLM port (ADR 0003).

Every call forces the role's tool, and routes only to providers that support
every parameter sent, so a provider that would ignore the tool or the
temperature is never picked.

Transient failures (a dropped connection, a rate limit, an overloaded server)
are retried with exponential backoff; permanent refusals fail at once. Schema
violations are never retried here — the service re-asks those with feedback.
"""

import json
import time
from collections.abc import Callable
from typing import Any

import httpx

from deliberation.application.ports import InvalidOutputError, LlmError, LlmResponse
from deliberation.domain.events import Usage

API_URL = "https://openrouter.ai/api/v1/chat/completions"
BACKOFF_SECONDS = (1.0, 2.0, 4.0)
MAX_ATTEMPTS = len(BACKOFF_SECONDS) + 1


def inline_refs(schema: dict[str, Any]) -> dict[str, Any]:
    """Replace every local ``$ref`` with the definition it points to and drop
    ``$defs``: some providers behind OpenRouter reject references. The turn
    schemas are not recursive, so this always terminates."""
    definitions = schema.get("$defs", {})

    def resolve(node: Any) -> Any:
        if isinstance(node, dict):
            siblings = {k: resolve(v) for k, v in node.items() if k not in ("$ref", "$defs")}
            if "$ref" in node:
                # Keys beside a reference (a description, say) override the target's.
                return {**resolve(definitions[node["$ref"].removeprefix("#/$defs/")]), **siblings}
            return siblings
        if isinstance(node, list):
            return [resolve(item) for item in node]
        return node

    resolved: dict[str, Any] = resolve(schema)
    return resolved


class OpenRouterClient:
    """Calls OpenRouter's OpenAI-compatible chat completions API, one forced
    tool call per agent turn."""

    def __init__(
        self,
        api_key: str,
        http: httpx.Client | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._api_key = api_key
        self._http = http or httpx.Client(timeout=120.0)
        self._clock = clock
        self._sleep = sleep

    def complete(
        self,
        *,
        model: str,
        temperature: float,
        system_prompt: str,
        briefing: str,
        tool_schema: dict[str, Any],
    ) -> LlmResponse:
        name = tool_schema["title"]  # the turn model's name, e.g. ProposerTurn
        payload = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": briefing},
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {"name": name, "parameters": inline_refs(tool_schema)},
                }
            ],
            "tool_choice": {"type": "function", "function": {"name": name}},
            "provider": {"require_parameters": True},
        }
        started = self._clock()
        for attempt in range(MAX_ATTEMPTS):
            try:
                response = self._http.post(
                    API_URL, json=payload, headers={"Authorization": f"Bearer {self._api_key}"}
                )
            except httpx.HTTPError as error:
                if attempt == MAX_ATTEMPTS - 1:
                    raise LlmError(f"OpenRouter could not be reached: {error}") from error
                self._sleep(BACKOFF_SECONDS[attempt])
                continue
            body = _json_body(response)
            if response.is_error or "error" in body:
                if not _retryable(response, body) or attempt == MAX_ATTEMPTS - 1:
                    raise LlmError(
                        f"OpenRouter refused the call to {model}: {_error_message(response, body)}"
                    )
                self._sleep(BACKOFF_SECONDS[attempt])
                continue
            break
        latency_ms = round((self._clock() - started) * 1000)
        usage = _usage(body, latency_ms)
        try:
            call = body["choices"][0]["message"]["tool_calls"][0]["function"]
        except (KeyError, IndexError, TypeError) as error:
            raise InvalidOutputError(f"{model} did not call the tool {name}", usage) from error
        try:
            arguments = json.loads(call["arguments"])
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise InvalidOutputError(
                f"{model} called the tool {name} with arguments that are not valid JSON: "
                f"{str(call.get('arguments'))[:500]}",
                usage,
            ) from error
        if not isinstance(arguments, dict):
            raise InvalidOutputError(f"{model} called {name} with non-object arguments", usage)
        return LlmResponse(arguments=arguments, usage=usage)


def _usage(body: dict[str, Any], latency_ms: int) -> Usage:
    """Tokens and cost as OpenRouter reports them; a provider may leave any of
    them out or null."""
    usage = body.get("usage") or {}
    return Usage(
        prompt_tokens=usage.get("prompt_tokens") or 0,
        completion_tokens=usage.get("completion_tokens") or 0,
        cost=usage.get("cost") or 0.0,
        latency_ms=latency_ms,
    )


def _json_body(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _retryable(response: httpx.Response, body: dict[str, Any]) -> bool:
    """Rate limits and server overloads may succeed on the next attempt; a bad
    key or empty credits never will. A provider can fail mid-call with status
    200 and an error body, so the body's code decides there."""
    code: Any = response.status_code
    if code == 200 and isinstance(body.get("error"), dict):
        code = body["error"].get("code", code)
    return code == 429 or (isinstance(code, int) and code >= 500)


def _error_message(response: httpx.Response, body: dict[str, Any]) -> str:
    """OpenRouter reports errors as ``{"error": {"code": ..., "message": ...}}``,
    sometimes with status 200 when the upstream provider failed mid-call."""
    error = body.get("error")
    if isinstance(error, dict):
        return f"{error.get('code', response.status_code)} {error.get('message', '')}".strip()
    return f"{response.status_code} {response.text[:200]}".strip()
