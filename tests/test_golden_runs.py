"""The committed golden runs (ticket 11): real runs of the three example
requests, kept exactly as the engine wrote them. Their quality is judged in
the local tuning log; this proves they are complete, unedited and replayable."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from deliberation.application.ports import LlmClient
from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import DecisionReady, Event
from deliberation.infrastructure.inputs import read_request_file
from deliberation.infrastructure.markdown import render_decision_markdown
from deliberation.infrastructure.run_folder import GOLDEN, read_trace
from deliberation.infrastructure.settings import load_settings
from deliberation.interfaces.server import create_app

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
GOLDEN_RUNS = sorted(p for p in (RUNS / GOLDEN).glob("*") if p.is_dir())

EXAMPLE_REQUESTS = {
    "goes-cold.md",
    "right-contact.md",
    "engagement-history.md",
}


def test_there_is_one_golden_run_for_each_example_request():
    requests = sorted(read_trace(run)[0]["request"] for run in GOLDEN_RUNS)

    assert requests == sorted(read_request_file(ROOT / "inputs" / f) for f in EXAMPLE_REQUESTS)


@pytest.mark.parametrize("run", GOLDEN_RUNS, ids=lambda p: p.name)
def test_a_golden_runs_decision_files_match_the_decision_in_its_trace(run: Path):
    adapter: TypeAdapter[Event] = TypeAdapter(Event)
    events = [adapter.validate_python(e) for e in read_trace(run)]
    assert events[0].type == "deliberation_started"
    assert isinstance(events[-1], DecisionReady)

    document = DecisionDocument.model_validate(events[-1].document)
    decision_json = (run / "decision.json").read_text(encoding="utf-8")
    assert DecisionDocument.model_validate_json(decision_json) == document
    assert (run / "decision.md").read_text(encoding="utf-8") == render_decision_markdown(document)


@pytest.mark.parametrize("run", GOLDEN_RUNS, ids=lambda p: p.name)
def test_a_golden_run_replays_without_an_api_key(run: Path):
    app = create_app(
        settings=load_settings(ROOT / "config" / "engine.yaml"),
        api_key=None,
        runs_dir=RUNS,
        presets_dir=ROOT / "inputs",
        llm_factory=no_live_runs,
    )
    client = TestClient(app)

    trace = client.get(f"/api/runs/{run.name}/trace")
    assert trace.status_code == 200
    assert trace.json() == read_trace(run)


def no_live_runs(api_key: str) -> LlmClient:
    raise AssertionError("a replay never calls a model")
