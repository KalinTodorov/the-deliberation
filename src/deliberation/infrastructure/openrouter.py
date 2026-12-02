"""The OpenRouter adapter: the one implementation of the LLM port (ADR 0003).

Every call forces the role's tool, and routes only to providers that support
every parameter sent, so a provider that would ignore the tool or the
temperature is never picked.
"""

import json
import time
from collections.abc import Callable
from typing import Any

import httpx

from deliberation.application.ports import LlmError, LlmResponse
from deliberation.domain.events import Usage

API_URL = "https://openrouter.ai/api/v1/chat/completions"


def inline_refs(schema: dict[str, Any]) -> dict[str, Any]:
    """Replace every local ``$ref`` with the definition it points to and drop
    ``$defs``: some providers behind OpenRouter reject references. The turn
    schemas are not recursive, so this always terminates."""
    definitions = schema.get("$defs", {})

    def resolve(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                return resolve(definitions[node["$ref"].removeprefix("#/$defs/")])
            return {key: resolve(value) for key, value in node.items() if key != "$defs"}
        if isinstance(node, list):
            return [resolve(item) for item in node]
        return node

    resolved: dict[str, Any] = resolve(schema)
    return resolved


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        http: httpx.Client | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._api_key = api_key
        self._http = http or httpx.Client(timeout=120.0)
        self._clock = clock

    def complete(
        self,
        *,
        model: str,
        temperature: float,
        system_prompt: str,
        briefing: str,
        tool_schema: dict[str, Any],
    ) -> LlmResponse:
        name = tool_schema.get("title", "respond")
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
        try:
            response = self._http.post(
                API_URL, json=payload, headers={"Authorization": f"Bearer {self._api_key}"}
            )
        except httpx.HTTPError as error:
            raise LlmError(f"OpenRouter could not be reached: {error}") from error
        latency_ms = round((self._clock() - started) * 1000)
        body = _json_body(response)
        if response.is_error or "error" in body:
            raise LlmError(
                f"OpenRouter refused the call to {model}: {_error_message(response, body)}"
            )
        try:
            call = body["choices"][0]["message"]["tool_calls"][0]["function"]
            arguments = json.loads(call["arguments"])
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
            raise LlmError(f"{model} did not call the tool {name} with JSON arguments") from error
        usage = body.get("usage") or {}
        return LlmResponse(
            arguments=arguments,
            usage=Usage(
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                cost=usage.get("cost", 0.0),
                latency_ms=latency_ms,
            ),
        )


def _json_body(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _error_message(response: httpx.Response, body: dict[str, Any]) -> str:
    """OpenRouter reports errors as ``{"error": {"code": ..., "message": ...}}``,
    sometimes with status 200 when the upstream provider failed mid-call."""
    error = body.get("error")
    if isinstance(error, dict):
        return f"{error.get('code', response.status_code)} {error.get('message', '')}".strip()
    return f"{response.status_code} {response.text[:200]}".strip()
