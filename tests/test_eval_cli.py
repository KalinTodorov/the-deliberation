"""``deliberation eval --grade``: re-grading committed runs from the command
line, with setup problems reported before any model is called (SPEC user
stories 9-10)."""

import json
from pathlib import Path
from typing import Any

import pytest

from deliberation.application.ports import LlmClient
from deliberation.infrastructure.settings import API_KEY_VARIABLE
from deliberation.interfaces import cli
from fakes import ScriptedLlm

ROOT = Path(__file__).resolve().parent.parent
GOES_COLD = "20261202-215334-the-crm-should-alert-us"
CONFIG = str(ROOT / "config" / "engine.yaml")


@pytest.fixture(autouse=True)
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run from an empty folder, so no real .env is read, against the real
    runs, inputs and example requests; reports go to a temporary folder."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv(API_KEY_VARIABLE, raising=False)
    monkeypatch.setattr(cli, "RUNS_DIR", ROOT / "runs")
    monkeypatch.setattr(cli, "PRESETS_DIR", ROOT / "inputs")
    monkeypatch.setattr(cli, "EXAMPLE_REQUESTS", ROOT / "docs" / "example-requests.md")
    monkeypatch.setattr(cli, "EVALS_DIR", tmp_path / "evals")
    monkeypatch.setattr(cli, "OpenRouterClient", no_model_calls)
    return tmp_path


def no_model_calls(api_key: str) -> LlmClient:
    raise AssertionError("a setup error is reported before any model is called")


def surfaced_everything(ambiguities: int) -> dict[str, Any]:
    return {
        "ambiguities": [
            {"number": n, "verdict": "surfaced", "evidence": "a quote", "reason": "dealt with"}
            for n in range(1, ambiguities + 1)
        ],
        "target_question": {"verdict": "reached", "evidence": "a quote", "reason": "decided"},
    }


def test_an_unknown_run_id_exits_2(monkeypatch: pytest.MonkeyPatch, capsys):
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    assert cli.main(["eval", "--config", CONFIG, "--grade", "20990101-000000-no-such-run"]) == 2
    assert "20990101-000000-no-such-run" in capsys.readouterr().err


def test_a_missing_api_key_exits_2(capsys):
    assert cli.main(["eval", "--config", CONFIG, "--grade", GOES_COLD]) == 2
    assert API_KEY_VARIABLE in capsys.readouterr().err


def test_a_run_whose_request_is_not_an_example_exits_2(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    examples = project / "example-requests.md"
    examples.write_text(
        "## 1. Contact identification — `right-contact.md`\n\n- A gap.\n\n**Question:** what?\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(cli, "EXAMPLE_REQUESTS", examples)
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    assert cli.main(["eval", "--config", CONFIG, "--grade", GOES_COLD]) == 2
    assert "not one of the example Feature Requests" in capsys.readouterr().err


def test_grading_a_golden_run_writes_the_report(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    llm = ScriptedLlm([surfaced_everything(5)])
    monkeypatch.setattr(cli, "OpenRouterClient", lambda api_key: llm)
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    code = cli.main(
        ["eval", "--config", CONFIG, "--grade", GOES_COLD, "--set", "grader.model=x/grader"]
    )

    assert code == 0
    (call,) = llm.calls
    assert call.model == "x/grader"
    assert "The CRM should alert us when our relationship with a country goes cold." in (
        call.briefing
    )
    (folder,) = (project / "evals").iterdir()
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    assert report["grader_model"] == "x/grader"
    assert report["headline"]["surfaced"] == 5
    (result,) = report["results"]
    assert (result["name"], result["run_id"], result["status"]) == (
        "goes-cold",
        GOES_COLD,
        "graded",
    )
    assert result["models"]["critic"] == "deepseek/deepseek-v4.1-flash-1017"
    assert result["run_stats"]["cost"] > 0
    assert (folder / "report.md").read_text(encoding="utf-8").startswith("# Eval report")
    output = capsys.readouterr().out
    assert "5/5 Hidden Ambiguities surfaced" in output
    assert str(folder) in output
