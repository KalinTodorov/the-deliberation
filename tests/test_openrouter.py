"""The OpenRouter adapter, against a mocked HTTP transport: no network."""

import json
from typing import Any

import httpx
import pytest

from deliberation.application.ports import InvalidOutputError, LlmError
from deliberation.domain.events import Usage
from deliberation.domain.turns import ProposerTurn
from deliberation.infrastructure.openrouter import OpenRouterClient

TOOL_ARGUMENTS = {"message": "Opening Proposal.", "confidence": {"score": 0.6, "reason": "early"}}


def completion(arguments: str = json.dumps(TOOL_ARGUMENTS), **usage: Any) -> dict[str, Any]:
    return {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {"name": "ProposerTurn", "arguments": arguments},
                        }
                    ],
                }
            }
        ],
        "usage": usage,
    }


class Recorder:
    def __init__(self, response: httpx.Response) -> None:
        self.response = response
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.response

    @property
    def body(self) -> dict[str, Any]:
        return json.loads(self.requests[-1].content)


def client_for(response: httpx.Response) -> tuple[OpenRouterClient, Recorder]:
    recorder = Recorder(response)
    http = httpx.Client(transport=httpx.MockTransport(recorder))
    ticks = iter([10.0, 11.25])  # the call starts at 10 s and ends at 11.25 s
    return OpenRouterClient(api_key="sk-test", http=http, clock=lambda: next(ticks)), recorder


def complete(client: OpenRouterClient) -> Any:
    return client.complete(
        model="anthropic/claude-haiku-5.5",
        temperature=0.7,
        system_prompt="You are the proposer.",
        briefing="Feature Request: alert us when a country goes cold.",
        tool_schema=ProposerTurn.model_json_schema(),
    )


def test_forces_the_tool_call_and_routes_only_to_providers_supporting_it():
    client, recorder = client_for(httpx.Response(200, json=completion()))
    complete(client)

    request = recorder.requests[-1]
    assert request.url == "https://openrouter.ai/api/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer sk-test"
    body = recorder.body
    assert body["model"] == "anthropic/claude-haiku-5.5"
    assert body["temperature"] == 0.7
    assert body["messages"] == [
        {"role": "system", "content": "You are the proposer."},
        {"role": "user", "content": "Feature Request: alert us when a country goes cold."},
    ]
    [tool] = body["tools"]
    assert tool["type"] == "function"
    assert body["tool_choice"] == {
        "type": "function",
        "function": {"name": tool["function"]["name"]},
    }
    assert body["provider"] == {"require_parameters": True}


def test_returns_the_tool_arguments_with_tokens_cost_and_latency():
    response = completion(prompt_tokens=1200, completion_tokens=340, cost=0.00215)
    client, _ = client_for(httpx.Response(200, json=response))
    result = complete(client)

    assert result.arguments == TOOL_ARGUMENTS
    assert result.usage == Usage(
        prompt_tokens=1200, completion_tokens=340, cost=0.00215, latency_ms=1250
    )


def test_an_http_error_is_reported_with_openrouters_message():
    error = {"error": {"code": 402, "message": "Insufficient credits"}}
    client, _ = client_for(httpx.Response(402, json=error))
    with pytest.raises(LlmError, match=r"402.*Insufficient credits"):
        complete(client)


def test_a_reply_without_the_tool_call_is_invalid_output_with_its_usage():
    reply = {
        "choices": [{"message": {"role": "assistant", "content": "Sure!"}}],
        "usage": {"prompt_tokens": 900, "completion_tokens": 4, "cost": 0.0009},
    }
    client, _ = client_for(httpx.Response(200, json=reply))
    with pytest.raises(InvalidOutputError, match="did not call the tool ProposerTurn") as raised:
        complete(client)
    assert raised.value.usage.prompt_tokens == 900


def test_tool_arguments_that_are_not_json_are_invalid_output():
    client, _ = client_for(httpx.Response(200, json=completion(arguments='{"message": "cut')))
    with pytest.raises(InvalidOutputError, match="not valid JSON"):
        complete(client)


def test_usage_a_provider_leaves_empty_counts_as_zero():
    response = completion(prompt_tokens=50, completion_tokens=None, cost=None)
    client, _ = client_for(httpx.Response(200, json=response))
    assert complete(client).usage == Usage(prompt_tokens=50, latency_ms=1250)


class Flaky:
    """A transport playing a script of outcomes: an Exception is raised,
    an httpx.Response is returned."""

    def __init__(self, *outcomes: httpx.Response | Exception) -> None:
        self.outcomes = list(outcomes)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def retry_client(
    *outcomes: httpx.Response | Exception,
) -> tuple[OpenRouterClient, Flaky, list[float]]:
    flaky = Flaky(*outcomes)
    http = httpx.Client(transport=httpx.MockTransport(flaky))
    ticks = iter([10.0, 11.25])
    sleeps: list[float] = []
    client = OpenRouterClient(
        api_key="sk-test", http=http, clock=lambda: next(ticks), sleep=sleeps.append
    )
    return client, flaky, sleeps


def test_a_dropped_connection_is_retried_with_backoff():
    client, flaky, sleeps = retry_client(
        httpx.ConnectError("connection reset"), httpx.Response(200, json=completion())
    )
    assert complete(client).arguments == TOOL_ARGUMENTS
    assert len(flaky.requests) == 2
    assert sleeps == [1.0]


def test_rate_limits_and_server_errors_are_retried():
    client, flaky, sleeps = retry_client(
        httpx.Response(429, json={"error": {"code": 429, "message": "Slow down"}}),
        httpx.Response(503, json={"error": {"code": 503, "message": "Overloaded"}}),
        httpx.Response(200, json=completion()),
    )
    assert complete(client).arguments == TOOL_ARGUMENTS
    assert len(flaky.requests) == 3
    assert sleeps == [1.0, 2.0]


def test_a_provider_failure_mid_call_with_a_server_code_is_retried():
    client, flaky, sleeps = retry_client(
        httpx.Response(200, json={"error": {"code": 502, "message": "Provider failed"}}),
        httpx.Response(200, json=completion()),
    )
    assert complete(client).arguments == TOOL_ARGUMENTS
    assert len(flaky.requests) == 2
    assert sleeps == [1.0]


def test_retries_give_up_after_the_last_attempt():
    outcomes = [httpx.Response(503, text="Overloaded") for _ in range(4)]
    client, flaky, sleeps = retry_client(*outcomes)
    with pytest.raises(LlmError, match="503"):
        complete(client)
    assert len(flaky.requests) == 4
    assert sleeps == [1.0, 2.0, 4.0]


def test_a_connection_that_never_recovers_is_reported_after_the_last_attempt():
    outcomes = [httpx.ConnectError("connection reset") for _ in range(4)]
    client, flaky, sleeps = retry_client(*outcomes)
    with pytest.raises(LlmError, match="could not be reached"):
        complete(client)
    assert len(flaky.requests) == 4
    assert sleeps == [1.0, 2.0, 4.0]


def test_a_permanent_refusal_is_not_retried():
    client, flaky, sleeps = retry_client(
        httpx.Response(402, json={"error": {"code": 402, "message": "Insufficient credits"}})
    )
    with pytest.raises(LlmError, match="Insufficient credits"):
        complete(client)
    assert len(flaky.requests) == 1
    assert sleeps == []


def test_invalid_output_is_not_retried_but_left_to_the_services_re_ask():
    reply = {"choices": [{"message": {"role": "assistant", "content": "Sure!"}}]}
    client, flaky, sleeps = retry_client(httpx.Response(200, json=reply))
    with pytest.raises(InvalidOutputError, match="did not call the tool"):
        complete(client)
    assert len(flaky.requests) == 1
    assert sleeps == []


def test_sends_the_tool_schema_with_its_references_inlined():
    client, recorder = client_for(httpx.Response(200, json=completion()))
    complete(client)

    parameters = recorder.body["tools"][0]["function"]["parameters"]
    assert "$ref" not in json.dumps(parameters)
    assert "$defs" not in parameters
    confidence = parameters["properties"]["confidence"]
    assert set(confidence["properties"]) == {"score", "reason"}
    response_item = parameters["properties"]["responses"]["items"]
    assert response_item["properties"]["action"]["enum"] == ["defend", "revise", "concede"]
