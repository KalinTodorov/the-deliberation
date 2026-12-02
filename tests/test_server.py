"""The demo server's HTTP API (ticket 06), with the scripted fake LLM injected
in place of OpenRouter: no API key or network is ever used."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from deliberation.application.config import EngineConfig
from deliberation.application.ports import LlmError
from deliberation.infrastructure.run_folder import TraceSink
from deliberation.infrastructure.settings import load_settings
from deliberation.interfaces.server import create_app
from fakes import ScriptedLlm, run_scripted
from scripts import CEILING_OF_3, REQUEST, SATISFIED_IN_ROUND_2

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = load_settings(ROOT / "config" / "engine.yaml")


def server(
    runs_dir: Path,
    api_key: str | None = "sk-test",
    script: list[dict[str, Any] | Exception] = SATISFIED_IN_ROUND_2,
) -> TestClient:
    app = create_app(
        settings=SETTINGS,
        api_key=api_key,
        runs_dir=runs_dir,
        presets_dir=ROOT / "inputs",
        llm_factory=lambda key: ScriptedLlm(script),
    )
    return TestClient(app)


@pytest.fixture
def runs_dir(tmp_path: Path) -> Path:
    return tmp_path / "runs"


def test_without_an_api_key_live_runs_are_reported_unavailable(runs_dir: Path):
    status = server(runs_dir, api_key=None).get("/api/status")

    assert status.status_code == 200
    assert status.json() == {"live_available": False, "models": SETTINGS.engine.models()}


def test_presets_are_the_three_example_requests_from_the_brief(runs_dir: Path):
    presets = server(runs_dir).get("/api/presets").json()

    assert {p["id"] for p in presets} == {"engagement-history", "goes-cold", "right-contact"}
    goes_cold = next(p for p in presets if p["id"] == "goes-cold")
    assert goes_cold == {
        "id": "goes-cold",
        "title": "Relationship goes cold",
        "request": "The CRM should alert us when our relationship with a country goes cold.",
    }


def stream_events(client: TestClient, run_id: str) -> list[dict[str, Any]]:
    """Read a run's server-sent events until the server closes the stream."""
    response = client.get(f"/api/runs/{run_id}/stream")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    return [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def start_run(client: TestClient, request: str = REQUEST) -> str:
    started = client.post("/api/runs", json={"request": request})
    assert started.status_code == 202
    return started.json()["run_id"]


def test_a_started_run_streams_live_the_same_events_its_trace_holds(runs_dir: Path):
    client = server(runs_dir)
    run_id = start_run(client)

    streamed = stream_events(client, run_id)

    assert streamed[0]["type"] == "deliberation_started"
    assert streamed[0]["request"] == REQUEST
    assert streamed[-1]["type"] == "decision_ready"
    assert client.get(f"/api/runs/{run_id}/trace").json() == streamed
    assert (runs_dir / run_id / "decision.md").is_file()


GOLDEN_ID = "20261201-090000-we-need-a-better-way"


def golden_run(runs_dir: Path) -> str:
    """A committed golden run, as runs/samples/ holds them."""
    run_scripted(SATISFIED_IN_ROUND_2, TraceSink(runs_dir / "samples" / GOLDEN_ID))
    return GOLDEN_ID


def test_without_an_api_key_golden_runs_still_replay(runs_dir: Path):
    client = server(runs_dir, api_key=None)
    run_id = golden_run(runs_dir)

    trace = client.get(f"/api/runs/{run_id}/trace").json()
    assert trace[0]["type"] == "deliberation_started"
    assert stream_events(client, run_id) == trace

    refused = client.post("/api/runs", json={"request": REQUEST})
    assert refused.status_code == 503
    assert "OPENROUTER_API_KEY" in refused.json()["detail"]


def test_the_runs_list_shows_golden_and_local_runs_with_their_ending(runs_dir: Path):
    golden_run(runs_dir)
    local_id = "20261202-101500-the-crm-should-alert-us"
    config = EngineConfig(termination=replace(EngineConfig().termination, round_ceiling=3))
    with pytest.raises(AssertionError):  # nothing scripted for the Summarizer: run fails
        run_scripted(CEILING_OF_3[:-1], TraceSink(runs_dir / local_id), config=config)

    runs = server(runs_dir).get("/api/runs").json()

    assert runs == [
        {
            "id": GOLDEN_ID,
            "golden": True,
            "request": REQUEST,
            "termination_reason": "satisfied",
            "rounds": 2,
            "outcome": "decision",
        },
        {
            "id": local_id,
            "golden": False,
            "request": REQUEST,
            "termination_reason": "ceiling",
            "rounds": 3,
            "outcome": "failed",
        },
    ]


@pytest.mark.parametrize(
    "run_id",
    [
        "%2e%2e",
        "..%2F..%2Fconfig",
        "..%5C..%5Cconfig",
        "20261201-090000-x%2F..%2F..%2Fconfig",
        "20261201-090000-UPPER",
        "engine.yaml",
    ],
)
@pytest.mark.parametrize("endpoint", ["trace", "stream"])
def test_a_malformed_run_id_is_rejected_and_reads_nothing(
    runs_dir: Path, run_id: str, endpoint: str
):
    golden_run(runs_dir)
    response = server(runs_dir).get(f"/api/runs/{run_id}/{endpoint}")

    assert response.status_code in (400, 404)
    assert "deliberation_started" not in response.text


def test_an_unknown_run_is_not_found(runs_dir: Path):
    response = server(runs_dir).get("/api/runs/20261201-090000-no-such-run/trace")

    assert response.status_code == 404


def test_a_failed_live_run_closes_its_stream_on_run_failed(runs_dir: Path):
    refused = LlmError("OpenRouter refused the call: 402 Insufficient credits")
    client = server(runs_dir, script=[SATISFIED_IN_ROUND_2[0], refused])
    run_id = start_run(client)

    streamed = stream_events(client, run_id)

    assert [e["type"] for e in streamed] == [
        "deliberation_started",
        "turn_completed",
        "run_failed",
    ]
    assert "Insufficient credits" in streamed[-1]["error"]
    assert client.get("/api/runs").json()[0]["outcome"] == "failed"


def test_a_run_that_cannot_start_still_closes_its_stream(runs_dir: Path):
    def no_client(api_key: str) -> ScriptedLlm:
        raise RuntimeError("no client")

    client = TestClient(
        create_app(
            settings=SETTINGS,
            api_key="sk-test",
            runs_dir=runs_dir,
            presets_dir=ROOT / "inputs",
            llm_factory=no_client,
        )
    )
    run_id = start_run(client)

    streamed = stream_events(client, run_id)

    assert [e["type"] for e in streamed] == ["run_failed"]
    assert "no client" in streamed[0]["error"]
