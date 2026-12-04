"""The demo server's HTTP API (ticket 06), with the scripted fake LLM injected
in place of OpenRouter: no API key or network is ever used."""

import json
import re
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from deliberation.application.config import EngineConfig
from deliberation.application.ports import LlmClient, LlmError
from deliberation.domain.events import DeliberationStarted, TurnCompleted
from deliberation.infrastructure.run_folder import TRACE, TraceSink
from deliberation.infrastructure.settings import Settings, load_settings
from deliberation.interfaces.server import VIEWER_DIR, create_app
from fakes import ScriptedLlm, run_scripted
from scripts import CEILING_OF_3, REQUEST, SATISFIED_IN_ROUND_2

ROOT = Path(__file__).resolve().parent.parent
# The shipped config, with the default termination rules the scripts are
# written against (a signal is valid from Round 2).
_SHIPPED = load_settings(ROOT / "config" / "engine.yaml")
SETTINGS = replace(
    _SHIPPED, engine=replace(_SHIPPED.engine, termination=EngineConfig().termination)
)


def server(
    runs_dir: Path,
    api_key: str | None = "sk-test",
    script: list[dict[str, Any] | Exception] = SATISFIED_IN_ROUND_2,
    llm_factory: Callable[[str], LlmClient] | None = None,
    clock: Callable[[], datetime] = datetime.now,
    settings: Settings = SETTINGS,
) -> TestClient:
    app = create_app(
        settings=settings,
        api_key=api_key,
        runs_dir=runs_dir,
        presets_dir=ROOT / "inputs",
        llm_factory=llm_factory or (lambda key: ScriptedLlm(script)),
        clock=clock,
    )
    return TestClient(app)


@pytest.fixture
def runs_dir(tmp_path: Path) -> Path:
    return tmp_path / "runs"


def test_without_an_api_key_live_runs_are_reported_unavailable(runs_dir: Path):
    status = server(runs_dir, api_key=None).get("/api/status")

    assert status.status_code == 200
    assert status.json()["live_available"] is False
    assert status.json()["models"] == SETTINGS.engine.models()


def test_with_an_api_key_live_runs_are_reported_available(runs_dir: Path):
    assert server(runs_dir).get("/api/status").json()["live_available"] is True


FREE = {"proposer": "a/free:free", "critic": "b/free:free", "summarizer": "a/free:free"}
PAID = {"proposer": "c/paid", "critic": "c/paid", "summarizer": "c/paid"}


def test_the_status_lists_the_model_sets_a_live_run_can_choose(runs_dir: Path):
    settings = replace(SETTINGS, model_sets={"free": FREE, "paid": PAID})

    status = server(runs_dir, settings=settings).get("/api/status").json()

    assert status["model_sets"] == {"free": FREE, "paid": PAID}


def test_a_live_run_deliberates_on_the_model_set_it_chose(runs_dir: Path):
    settings = replace(SETTINGS, model_sets={"free": FREE, "paid": PAID})
    client = server(runs_dir, settings=settings)

    started = client.post("/api/runs", json={"request": REQUEST, "model_set": "paid"})
    assert started.status_code == 202

    events = stream_events(client, started.json()["run_id"])
    assert events[0]["models"] == PAID
    assert events[-1]["type"] == "decision_ready"


def test_a_live_run_without_a_model_set_uses_the_configured_models(runs_dir: Path):
    settings = replace(SETTINGS, model_sets={"free": FREE, "paid": PAID})
    client = server(runs_dir, settings=settings)

    events = stream_events(client, start_run(client))

    assert events[0]["models"] == SETTINGS.engine.models()


PAID_CHOICES = {"proposer": ["c/paid", "d/paid"], "critic": ["c/paid", "e/paid"]}


def test_the_status_lists_the_models_a_live_run_can_pick(runs_dir: Path):
    settings = replace(SETTINGS, model_sets={"paid": PAID}, model_choices={"paid": PAID_CHOICES})

    status = server(runs_dir, settings=settings).get("/api/status").json()

    assert status["model_choices"] == {"paid": PAID_CHOICES}


def test_a_live_run_deliberates_on_the_proposer_and_critic_it_picked(runs_dir: Path):
    settings = replace(SETTINGS, model_sets={"paid": PAID}, model_choices={"paid": PAID_CHOICES})
    client = server(runs_dir, settings=settings)

    started = client.post(
        "/api/runs",
        json={
            "request": REQUEST,
            "model_set": "paid",
            "models": {"proposer": "d/paid", "critic": "e/paid"},
        },
    )
    assert started.status_code == 202

    events = stream_events(client, started.json()["run_id"])
    assert events[0]["models"] == {"proposer": "d/paid", "critic": "e/paid", "summarizer": "c/paid"}


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        ({"model_set": "paid", "models": {"critic": "x/other"}}, "not a critic model"),
        ({"model_set": "paid", "models": {"summarizer": "d/paid"}}, "not a summarizer model"),
        ({"models": {"critic": "e/paid"}}, "within a model set"),
    ],
    ids=["unlisted-model", "unchoosable-role", "no-model-set"],
)
def test_a_model_not_listed_for_the_set_starts_no_run(
    runs_dir: Path, body: dict[str, Any], detail: str
):
    settings = replace(SETTINGS, model_sets={"paid": PAID}, model_choices={"paid": PAID_CHOICES})
    client = server(runs_dir, settings=settings)

    refused = client.post("/api/runs", json={"request": REQUEST, **body})

    assert refused.status_code == 422
    assert detail in refused.json()["detail"]
    assert client.get("/api/runs").json() == []


def test_an_unknown_model_set_starts_no_run(runs_dir: Path):
    client = server(runs_dir, settings=replace(SETTINGS, model_sets={"free": FREE}))

    refused = client.post("/api/runs", json={"request": REQUEST, "model_set": "paid"})

    assert refused.status_code == 422
    assert "paid" in refused.json()["detail"]
    assert client.get("/api/runs").json() == []


def test_presets_are_the_example_requests_in_inputs(runs_dir: Path):
    presets = server(runs_dir).get("/api/presets").json()

    assert {p["id"] for p in presets} == {f.stem for f in (ROOT / "inputs").glob("*.md")}
    assert {"engagement-history", "goes-cold", "right-contact"} <= {p["id"] for p in presets}
    goes_cold = next(p for p in presets if p["id"] == "goes-cold")
    assert goes_cold == {
        "id": "goes-cold",
        "title": "Relationship goes cold",
        "request": "The CRM should alert us when our relationship with a country goes cold.",
    }


def stream_data(client: TestClient, run_id: str) -> list[str]:
    """Read a run's server-sent events until the server closes the stream;
    return each event's data exactly as sent."""
    response = client.get(f"/api/runs/{run_id}/stream")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    return [
        line.removeprefix("data: ")
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def stream_events(client: TestClient, run_id: str) -> list[dict[str, Any]]:
    return [json.loads(data) for data in stream_data(client, run_id)]


def trace_lines(folder: Path) -> list[str]:
    return (folder / TRACE).read_text(encoding="utf-8").splitlines()


def start_run(client: TestClient, request: str = REQUEST) -> str:
    started = client.post("/api/runs", json={"request": request})
    assert started.status_code == 202
    return started.json()["run_id"]


def test_a_started_run_streams_live_the_same_events_its_trace_holds(runs_dir: Path):
    client = server(runs_dir)
    run_id = start_run(client)

    streamed = stream_data(client, run_id)

    # Byte for byte what the trace file holds: live and replay are the same data.
    assert streamed == trace_lines(runs_dir / run_id)
    events = [json.loads(data) for data in streamed]
    assert events[0]["type"] == "deliberation_started"
    assert events[0]["request"] == REQUEST
    assert events[-1]["type"] == "decision_ready"
    assert client.get(f"/api/runs/{run_id}/trace").json() == events
    assert (runs_dir / run_id / "decision.md").is_file()


SAMPLE_ID = "20261201-090000-we-need-a-better-way"


def sample_run(runs_dir: Path) -> str:
    """A committed sample run, as runs/samples/ holds them."""
    run_scripted(SATISFIED_IN_ROUND_2, TraceSink(runs_dir / "samples" / SAMPLE_ID))
    return SAMPLE_ID


def test_without_an_api_key_sample_runs_still_replay(runs_dir: Path):
    client = server(runs_dir, api_key=None)
    run_id = sample_run(runs_dir)

    trace = client.get(f"/api/runs/{run_id}/trace").json()
    assert trace[0]["type"] == "deliberation_started"
    assert stream_data(client, run_id) == trace_lines(runs_dir / "samples" / run_id)

    refused = client.post("/api/runs", json={"request": REQUEST})
    assert refused.status_code == 503
    assert "OPENROUTER_API_KEY" in refused.json()["detail"]


def test_the_runs_list_shows_sample_and_local_runs_with_their_ending(runs_dir: Path):
    sample_run(runs_dir)
    local_id = "20261202-101500-the-crm-should-alert-us"
    config = EngineConfig(termination=replace(EngineConfig().termination, round_ceiling=3))
    with pytest.raises(AssertionError):  # nothing scripted for the Summarizer: run fails
        run_scripted(CEILING_OF_3[:-1], TraceSink(runs_dir / local_id), config=config)

    runs = server(runs_dir).get("/api/runs").json()

    assert runs == [
        {
            "id": SAMPLE_ID,
            "sample": True,
            "request": REQUEST,
            "termination_reason": "satisfied",
            "rounds": 2,
            "outcome": "decision",
        },
        {
            "id": local_id,
            "sample": False,
            "request": REQUEST,
            "termination_reason": "ceiling",
            "rounds": 3,
            "outcome": "failed",
        },
    ]


@pytest.mark.parametrize("endpoint", ["trace", "stream"])
@pytest.mark.parametrize(
    "run_id", ["%2e%2e", "..%5C..%5Cconfig", "20261201-090000-UPPER", "engine.yaml"]
)
def test_a_malformed_run_id_is_rejected(runs_dir: Path, run_id: str, endpoint: str):
    sample_run(runs_dir)
    response = server(runs_dir).get(f"/api/runs/{run_id}/{endpoint}")

    assert response.status_code == 400
    assert "is not a run ID" in response.json()["detail"]


@pytest.mark.parametrize("endpoint", ["trace", "stream"])
@pytest.mark.parametrize("run_id", ["..%2F..%2Fconfig", "20261201-090000-x%2F..%2F..%2Fconfig"])
def test_a_run_id_holding_a_slash_matches_no_route(runs_dir: Path, run_id: str, endpoint: str):
    sample_run(runs_dir)
    response = server(runs_dir).get(f"/api/runs/{run_id}/{endpoint}")

    assert response.status_code == 404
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


def test_a_model_client_that_cannot_be_made_starts_no_run(runs_dir: Path):
    def no_client(api_key: str) -> LlmClient:
        raise RuntimeError("no client")

    client = server(runs_dir, llm_factory=no_client)
    response = client.post("/api/runs", json={"request": REQUEST})

    assert response.status_code == 500
    assert "no client" in response.json()["detail"]
    assert client.get("/api/runs").json() == []


def test_the_same_request_started_twice_in_one_second_is_refused(runs_dir: Path):
    client = server(runs_dir, clock=lambda: datetime(2026, 12, 2, 10, 0, 0))
    start_run(client)

    again = client.post("/api/runs", json={"request": REQUEST})

    assert again.status_code == 409


def test_the_viewer_page_is_served_at_the_root(runs_dir: Path):
    page = server(runs_dir, api_key=None).get("/")

    assert page.status_code == 200
    assert page.headers["content-type"].startswith("text/html")
    assert "The Deliberation" in page.text


def test_every_asset_the_viewer_loads_is_served_with_a_type_the_browser_accepts(runs_dir: Path):
    client = server(runs_dir, api_key=None)
    expected = {".js": "text/javascript", ".css": "text/css"}
    # Start from what the page links to, then follow the modules' own imports.
    to_visit = re.findall(r'(?:src|href)="\./([^"]+)"', client.get("/").text)
    seen: set[str] = set()
    while to_visit:
        asset = to_visit.pop()
        if asset in seen:
            continue
        seen.add(asset)
        response = client.get(f"/{asset}")
        assert response.status_code == 200, asset
        # Browsers refuse an ES module served as anything but JavaScript.
        assert response.headers["content-type"].startswith(expected[Path(asset).suffix]), asset
        if asset.endswith(".js"):
            to_visit += re.findall(r'from "\./([^"]+)"', response.text)

    assert {Path(a).suffix for a in seen} >= set(expected)


def test_the_viewer_is_revalidated_so_an_update_is_never_mixed_with_a_cached_module(
    runs_dir: Path,
):
    client = server(runs_dir, api_key=None)

    for asset in ("", "app.js", "timeline.js", "viewer.css"):
        assert client.get(f"/{asset}").headers["cache-control"] == "no-cache", asset


def test_the_viewer_loads_nothing_from_the_internet(runs_dir: Path):
    client = server(runs_dir, api_key=None)
    files = [p for p in VIEWER_DIR.iterdir() if p.is_file()]
    assert {p.suffix for p in files} >= {".html", ".css", ".js"}

    for file in files:
        # The SVG namespace is a name the browser never fetches.
        served = client.get(f"/{file.name}").text.replace('"http://www.w3.org/2000/svg"', "")
        # No absolute or protocol-relative URL: no CDN, web font or analytics.
        assert not re.search(r"https?:|(?:src|href)=\"//|url\(\s*['\"]?//", served), file.name


def test_a_run_whose_trace_never_ended_is_reported_interrupted(runs_dir: Path):
    # The server stopped mid-run: the trace has no decision_ready or run_failed.
    run_id = "20261202-101500-the-crm-should-alert-us"
    sink = TraceSink(runs_dir / run_id)
    sink.emit(DeliberationStarted(request=REQUEST, models={}, round_ceiling=6))
    sink.emit(
        TurnCompleted(round=1, role="proposer", message="m", confidence=0.5, confidence_reason="r")
    )
    client = server(runs_dir)

    assert client.get("/api/runs").json()[0]["outcome"] == "interrupted"
    streamed = stream_events(client, run_id)
    # The stream still ends on run_failed, so a browser does not reconnect forever.
    assert [e["type"] for e in streamed] == [
        "deliberation_started",
        "turn_completed",
        "run_failed",
    ]
    assert "interrupted" in streamed[-1]["error"]
