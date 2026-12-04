"""Grading a finished run from the viewer: the demo server's grade endpoints,
with the scripted fake LLM standing in for both the debate and the Grader.
The Grader grades the run's Decision Document against its example Feature
Request's Hidden Ambiguities and Target Question, as an Eval does."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from deliberation.application.ports import LlmClient, LlmError
from deliberation.domain.evaluation import Expectation
from deliberation.infrastructure.run_folder import DecisionSink, TraceSink
from deliberation.infrastructure.settings import load_settings
from deliberation.interfaces.server import create_app
from fakes import ScriptedLlm, run_scripted
from scripts import REQUEST, SATISFIED_IN_ROUND_2

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = load_settings(ROOT / "config" / "engine.yaml")
RUN_ID = "20261202-120000-we-need-a-better-way"
RIGHT_CONTACT = Expectation(
    name="right-contact",
    title="Contact identification",
    request=REQUEST,
    hidden_ambiguities=[
        "What happens when contacts change roles or leave?",
        "Who maintains the designation?",
    ],
    target_question="seniority, project relevance, recent engagement, or a combination?",
)


def server(
    runs_dir: Path,
    grader: list[dict[str, Any] | Exception],
    api_key: str | None = "sk-test",
    expectations: list[Expectation] | None = None,
) -> TestClient:
    """The server, whose model client answers as the Grader from ``grader``."""

    def llm_factory(key: str) -> LlmClient:
        return ScriptedLlm(grader)

    app = create_app(
        settings=SETTINGS,
        api_key=api_key,
        runs_dir=runs_dir,
        presets_dir=ROOT / "inputs",
        llm_factory=llm_factory,
        expectations=[RIGHT_CONTACT] if expectations is None else expectations,
    )
    return TestClient(app)


def finished_run(runs_dir: Path, run_id: str = RUN_ID, sample: bool = False) -> str:
    """A finished run of the example request, with its Decision Document:
    local, or sample as runs/samples/ holds them."""
    folder = runs_dir / "samples" / run_id if sample else runs_dir / run_id
    run_scripted(SATISFIED_IN_ROUND_2, TraceSink(folder), DecisionSink(folder))
    return run_id


def answer(*kinds: str, target: str = "reached") -> dict[str, Any]:
    return {
        "ambiguities": [
            {"number": n, "verdict": kind, "evidence": f"quote {n}", "reason": "r"}
            for n, kind in enumerate(kinds, start=1)
        ],
        "target_question": {"verdict": target, "evidence": "S1 primary contact", "reason": "r"},
    }


@pytest.fixture
def runs_dir(tmp_path: Path) -> Path:
    return tmp_path / "runs"


def test_a_finished_example_run_is_graded_and_its_grade_kept(runs_dir: Path):
    run_id = finished_run(runs_dir)
    client = server(runs_dir, [answer("surfaced", "missed")])

    before = client.get(f"/api/runs/{run_id}/grade").json()
    assert before["gradable"] is True
    assert before["available"] is True
    assert before["grade"] is None

    graded = client.post(f"/api/runs/{run_id}/grade")
    assert graded.status_code == 200
    assert graded.json()["grader_model"] == "deepseek/deepseek-v4.1-flash-1017"
    result = graded.json()["result"]
    assert result["status"] == "graded"
    assert result["name"] == "right-contact"
    assert [(a["ambiguity"], a["verdict"]) for a in result["ambiguities"]] == [
        ("What happens when contacts change roles or leave?", "surfaced"),
        ("Who maintains the designation?", "missed"),
    ]
    assert result["target_verdict"]["verdict"] == "reached"

    # Kept in the run folder: a new server, with no Grader answers, still shows it.
    after = server(runs_dir, []).get(f"/api/runs/{run_id}/grade").json()
    assert after["grade"] == graded.json()
    assert (runs_dir / run_id / "grade.json").is_file()


def test_a_run_of_a_request_with_no_expectations_cannot_be_graded(runs_dir: Path):
    run_id = finished_run(runs_dir)
    other = RIGHT_CONTACT.model_copy(update={"request": "Another request."})
    client = server(runs_dir, [], expectations=[other])  # no Grader call may be made

    shown = client.get(f"/api/runs/{run_id}/grade").json()
    assert shown["gradable"] is False
    assert "example Feature Requests" in shown["reason"]

    refused = client.post(f"/api/runs/{run_id}/grade")
    assert refused.status_code == 422
    assert not (runs_dir / run_id / "grade.json").exists()


def test_a_run_with_no_decision_document_cannot_be_graded(runs_dir: Path):
    folder = runs_dir / RUN_ID
    with pytest.raises(AssertionError):  # nothing scripted for the Summarizer: run fails
        run_scripted(SATISFIED_IN_ROUND_2[:-1], TraceSink(folder), DecisionSink(folder))
    client = server(runs_dir, [])

    assert client.get(f"/api/runs/{RUN_ID}/grade").json()["gradable"] is False
    assert client.post(f"/api/runs/{RUN_ID}/grade").status_code == 422


def test_without_an_api_key_a_run_is_not_graded(runs_dir: Path):
    run_id = finished_run(runs_dir)
    client = server(runs_dir, [], api_key=None)

    shown = client.get(f"/api/runs/{run_id}/grade").json()
    assert shown["gradable"] is True
    assert shown["available"] is False  # so the viewer can say why before a click
    refused = client.post(f"/api/runs/{run_id}/grade")
    assert refused.status_code == 503
    assert "OPENROUTER_API_KEY" in refused.json()["detail"]


def test_a_failed_grader_call_is_reported_as_a_grading_failure(runs_dir: Path):
    run_id = finished_run(runs_dir)
    client = server(runs_dir, [LlmError("the provider is down")])

    graded = client.post(f"/api/runs/{run_id}/grade")

    assert graded.status_code == 200
    result = graded.json()["result"]
    assert result["status"] == "grading_failed"
    assert "the provider is down" in result["error"]
    assert result["ambiguities"] == []
    # Kept like any grade, so the viewer shows why; grading again replaces it.
    assert client.get(f"/api/runs/{run_id}/grade").json()["grade"] == graded.json()


def test_a_sample_run_keeps_its_committed_grade(runs_dir: Path):
    run_id = finished_run(runs_dir, sample=True)
    first = server(runs_dir, [answer("surfaced", "partly")])
    # A sample run without a grade can be graded once, to commit the result.
    graded = first.post(f"/api/runs/{run_id}/grade").json()
    kept = runs_dir / "samples" / run_id / "grade.json"
    committed = kept.read_text(encoding="utf-8")

    client = server(runs_dir, [answer("missed", "missed")])
    shown = client.get(f"/api/runs/{run_id}/grade").json()
    assert shown["gradable"] is False
    assert "sample" in shown["reason"]
    assert shown["grade"] == graded

    refused = client.post(f"/api/runs/{run_id}/grade")
    assert refused.status_code == 422
    assert kept.read_text(encoding="utf-8") == committed
