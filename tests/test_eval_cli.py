"""``deliberation eval --grade``: re-grading committed runs from the command
line, with setup problems reported before any model is called (SPEC user
stories 9-10)."""

import json
from pathlib import Path
from typing import Any

import pytest

from deliberation.application.ports import LlmClient, LlmError
from deliberation.infrastructure.settings import API_KEY_VARIABLE
from deliberation.interfaces import cli
from fakes import ScriptedLlm
from scripts import SATISFIED_IN_ROUND_2

ROOT = Path(__file__).resolve().parent.parent
# The committed sample runs, by request file.
RIGHT_CONTACT = "20261203-201141-we-need-a-better-way"
GOES_COLD = "20261203-201141-the-crm-should-alert-us"
ENGAGEMENT_HISTORY = "20261203-200144-project-managers-should-be-able"
CONFIG = str(ROOT / "config" / "engine.yaml")


@pytest.fixture(autouse=True)
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run from an empty folder, so no real .env is read, against the real
    runs, inputs and example requests; reports go to a temporary folder."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv(API_KEY_VARIABLE, raising=False)
    monkeypatch.setattr(cli, "RUNS_DIR", ROOT / "runs")
    monkeypatch.setattr(cli, "PRESETS_DIR", ROOT / "inputs")
    monkeypatch.setattr(cli, "EXAMPLE_REQUESTS", ROOT / "config" / "example-requests.md")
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
        # Every example request lists two Pitfalls and an Expected Owner.
        "pitfalls": [
            {"number": n, "verdict": "avoided", "evidence": "", "reason": "not committed"}
            for n in (1, 2)
        ],
        "owner": {"verdict": "owned", "evidence": "a quote", "reason": "named"},
    }


@pytest.mark.parametrize(
    "run_id",
    ["20990101-000000-no-such-run", "../config", "samples", "not a run id"],
    ids=["unknown", "path", "folder", "malformed"],
)
def test_an_unknown_run_id_exits_2(run_id: str, monkeypatch: pytest.MonkeyPatch, capsys):
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    assert cli.main(["eval", "--config", CONFIG, "--grade", run_id]) == 2
    assert f"No run '{run_id}'" in capsys.readouterr().err


def test_one_unknown_run_among_good_ones_exits_2_before_grading_any(
    monkeypatch: pytest.MonkeyPatch, project: Path, capsys
):
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    code = cli.main(
        ["eval", "--config", CONFIG, "--grade", GOES_COLD, "20990101-000000-no-such-run"]
    )

    assert code == 2
    assert not (project / "evals").exists()


def test_a_run_without_a_decision_document_exits_2(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    failed = project / "runs" / "20261202-120000-the-crm-should-alert-us"
    failed.mkdir(parents=True)
    events = [
        {
            "type": "deliberation_started",
            "request": "The CRM should alert us when our relationship with a country goes cold.",
            "models": {},
            "round_ceiling": 6,
        },
        {"type": "run_failed", "error": "proposer: OpenRouter could not be reached"},
    ]
    (failed / "trace.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in events), encoding="utf-8"
    )
    monkeypatch.setattr(cli, "RUNS_DIR", project / "runs")
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    assert cli.main(["eval", "--config", CONFIG, "--grade", failed.name]) == 2
    assert "has no Decision Document to grade" in capsys.readouterr().err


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


def test_grading_a_sample_run_writes_the_report(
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
    assert (result["termination_reason"], result["rounds"]) == ("satisfied", 3)
    assert result["models"]["critic"] == "deepseek/deepseek-v4.1-flash-1017"
    assert result["run_stats"]["prompt_tokens"] == 56793
    assert (folder / "report.md").read_text(encoding="utf-8").startswith("# Eval report")
    output = capsys.readouterr().out
    assert "5/5 Hidden Ambiguities surfaced" in output
    assert str(folder) in output


def test_several_sample_runs_are_each_graded_against_their_own_request(
    project: Path, monkeypatch: pytest.MonkeyPatch
):
    # The example requests list 6 Hidden Ambiguities for engagement-history and
    # 5 for right-contact: a run matched to the wrong request would fail grading.
    llm = ScriptedLlm([surfaced_everything(6), surfaced_everything(5)])
    monkeypatch.setattr(cli, "OpenRouterClient", lambda api_key: llm)
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    code = cli.main(["eval", "--config", CONFIG, "--grade", ENGAGEMENT_HISTORY, RIGHT_CONTACT])

    assert code == 0
    assert "full history of engagement" in llm.calls[0].briefing
    assert "right person to contact" in llm.calls[1].briefing
    (folder,) = (project / "evals").iterdir()
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    assert [(r["name"], r["run_id"], r["status"]) for r in report["results"]] == [
        ("engagement-history", ENGAGEMENT_HISTORY, "graded"),
        ("right-contact", RIGHT_CONTACT, "graded"),
    ]
    assert [r["rounds"] for r in report["results"]] == [3, 3]
    assert report["headline"]["surfaced"] == 11


def test_a_grading_failure_is_reported_not_counted_as_missed(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    llm = ScriptedLlm([{"ambiguities": []}, {"ambiguities": []}])
    monkeypatch.setattr(cli, "OpenRouterClient", lambda api_key: llm)
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    assert cli.main(["eval", "--config", CONFIG, "--grade", GOES_COLD]) == 0

    output = capsys.readouterr().out
    assert (
        "goes-cold (20261203-201141-the-crm-should-alert-us): grading failed: grader produced"
        in output
    )
    assert "0/0 Hidden Ambiguities surfaced (0 partly, 0 missed)" in output
    assert "1 grading failed" in output


# Fresh Deliberations: deliberation eval [--only NAME ...] [--model-set SET].


@pytest.mark.parametrize(
    ("arguments", "problem"),
    [
        (["--only", "goes-cold", "no-such-request"], "No example request 'no-such-request'"),
        (["--model-set", "cheap"], "No model set 'cheap'"),
        (["--jobs", "0"], "--jobs must be at least 1"),
        (["--grade", GOES_COLD, "--only", "goes-cold"], "--grade re-grades existing runs"),
        (["--grade", GOES_COLD, "--model-set", "paid"], "--grade re-grades existing runs"),
    ],
    ids=["unknown-request", "unknown-model-set", "no-jobs", "grade-and-only", "grade-and-set"],
)
def test_a_bad_fresh_eval_exits_2_before_any_model_is_called(
    arguments: list[str], problem: str, project: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    assert cli.main(["eval", "--config", CONFIG, *arguments]) == 2
    assert problem in capsys.readouterr().err
    assert not (project / "evals").exists()


def test_a_fresh_eval_needs_an_api_key(capsys):
    assert cli.main(["eval", "--config", CONFIG, "--only", "goes-cold"]) == 2
    assert API_KEY_VARIABLE in capsys.readouterr().err


def test_a_fresh_eval_deliberates_writes_the_run_folder_and_grades_it(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    llm = ScriptedLlm([*SATISFIED_IN_ROUND_2, surfaced_everything(5)])
    monkeypatch.setattr(cli, "OpenRouterClient", lambda api_key: llm)
    monkeypatch.setattr(cli, "RUNS_DIR", project / "runs")
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    code = cli.main(
        [
            "eval",
            "--config",
            CONFIG,
            "--only",
            "goes-cold",
            "--model-set",
            "paid",
            "--set",
            "critic.model=x/critic",
            "--set",
            "grader.model=x/grader",
            "--set",
            "termination.min_round=2",  # the script signals in Round 2
        ]
    )

    assert code == 0
    # The model set and the overrides reach the debate; the overrides the Grader.
    assert [c.model for c in llm.calls] == [
        "deepseek/deepseek-v4.1-flash-1017",
        "x/critic",
        "deepseek/deepseek-v4.1-flash-1017",
        "x/critic",
        "deepseek/deepseek-v4.1-flash-1017",
        "x/grader",
    ]
    assert "goes cold" in llm.calls[0].briefing
    (run,) = (project / "runs").iterdir()
    assert run.name.endswith("-the-crm-should-alert-us")
    assert {p.name for p in run.iterdir()} == {"trace.jsonl", "decision.json", "decision.md"}
    (folder,) = (project / "evals").iterdir()
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    (result,) = report["results"]
    assert (result["name"], result["run_id"], result["status"]) == ("goes-cold", run.name, "graded")
    output = capsys.readouterr().out
    assert f"[1/1] goes-cold ({run.name}): 5/5 surfaced" in output
    assert "1/1 runs completed · 5/5 Hidden Ambiguities surfaced" in output


def test_a_fresh_eval_reports_an_aborted_deliberation_as_failed(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    llm = ScriptedLlm([LlmError("OpenRouter could not be reached")])
    monkeypatch.setattr(cli, "OpenRouterClient", lambda api_key: llm)
    monkeypatch.setattr(cli, "RUNS_DIR", project / "runs")
    monkeypatch.setenv(API_KEY_VARIABLE, "test-key")

    assert cli.main(["eval", "--config", CONFIG, "--only", "goes-cold"]) == 0

    output = capsys.readouterr().out
    assert "run failed: proposer: OpenRouter could not be reached" in output
    assert "0/1 runs completed" in output
