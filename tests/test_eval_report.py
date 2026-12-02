"""The Eval report: Markdown for people, JSON for scripts, in its own
timestamped folder (SPEC user stories 22-29)."""

import json
from datetime import datetime
from pathlib import Path

from deliberation.domain.decision import RunStats
from deliberation.domain.evaluation import (
    EvalReport,
    GradedAmbiguity,
    RequestResult,
    TargetQuestionVerdict,
    headline,
)
from deliberation.domain.events import Usage
from deliberation.infrastructure.eval_report import new_eval_folder, write_report

GRADED = RequestResult(
    name="goes-cold",
    title="Relationship health",
    run_id="20261202-215334-the-crm-should-alert-us",
    status="graded",
    termination_reason="satisfied",
    rounds=3,
    models={"proposer": "p/model", "critic": "c/model", "summarizer": "s/model"},
    run_stats=RunStats(prompt_tokens=1200, completion_tokens=300, cost=0.0123),
    grading_usage=Usage(prompt_tokens=900, completion_tokens=80, cost=0.002),
    ambiguities=[
        GradedAmbiguity(
            ambiguity='"Cold" has no measurable definition.',
            verdict="surfaced",
            evidence="cooling at 60 days, cold at 90",
            reason="Defines cold as a recency rule.",
        ),
        GradedAmbiguity(
            ambiguity="How are false positives handled?",
            verdict="missed",
            evidence="",
            reason="Nothing on alerts that fire for dormant-by-design relationships.",
        ),
    ],
    target_question="frequency, qualitative assessment, or a combination?",
    target_verdict=TargetQuestionVerdict(
        verdict="reached", evidence="combined health score", reason="Chooses a combination."
    ),
)
FAILED = RequestResult(
    name="right-contact",
    title="Contact identification",
    run_id="20261202-215330-we-need-a-better-way",
    status="grading_failed",
    error="grader produced invalid output twice",
    termination_reason="stalemate",
    rounds=4,
    target_question="seniority, or a combination?",
)
REPORT = EvalReport(
    created="2026-12-02T14:30:12",
    grader_model="anthropic/claude-haiku-5.5",
    headline=headline([GRADED, FAILED]),
    results=[GRADED, FAILED],
)


def test_an_eval_gets_its_own_timestamped_folder(tmp_path: Path):
    folder = new_eval_folder(tmp_path / "evals", datetime(2026, 12, 2, 14, 30, 12))
    assert folder == tmp_path / "evals" / "20261202-143012"


def test_the_markdown_report_leads_with_the_headline_then_each_request(tmp_path: Path):
    write_report(tmp_path, REPORT)
    markdown = (tmp_path / "report.md").read_text(encoding="utf-8")

    lines = markdown.splitlines()
    assert lines[0] == "# Eval report"
    assert (
        "**2/2 runs completed · 1/2 Hidden Ambiguities surfaced (0 partly, 1 missed) · "
        "1/1 Target Questions reached · 1 grading failed**"
    ) in lines
    assert "- Grader: anthropic/claude-haiku-5.5" in lines
    expected_in_order = [
        "## Relationship health (`goes-cold`)",
        "Run: `20261202-215334-the-crm-should-alert-us` · satisfied · 3 Rounds",
        "Models: proposer=p/model, critic=c/model, summarizer=s/model",
        "Debate: 1200 prompt + 300 completion tokens, $0.0123",
        '| 1 | "Cold" has no measurable definition. | surfaced | cooling at 60 days, cold at 90 |',
        "| 2 | How are false positives handled? | **missed** | — "
        "| Nothing on alerts that fire for dormant-by-design relationships. |",
        "**Target Question:** frequency, qualitative assessment, or a combination? — **reached**",
        "## Contact identification (`right-contact`)",
        "**Grading failed:** grader produced invalid output twice",
    ]
    positions = [markdown.find(fragment) for fragment in expected_in_order]
    assert -1 not in positions, dict(zip(expected_in_order, positions, strict=True))
    assert positions == sorted(positions)


def test_the_json_report_holds_the_whole_result(tmp_path: Path):
    write_report(tmp_path, REPORT)
    data = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))

    assert EvalReport.model_validate(data) == REPORT
    assert data["headline"]["surfaced"] == 1
    assert data["results"][0]["ambiguities"][1]["verdict"] == "missed"
    assert data["results"][1]["status"] == "grading_failed"


def test_quoted_evidence_cannot_break_the_verdict_table(tmp_path: Path):
    # The Grader quotes the Decision Document, which has tables and line breaks.
    quoted = GRADED.model_copy(
        update={
            "ambiguities": [
                GradedAmbiguity(
                    ambiguity="Who is alerted?",
                    verdict="partly",
                    evidence="| 2 | 3 | -1 |\nthe coordinator",
                    reason="Names a role | not a rule.",
                )
            ],
            "target_verdict": TargetQuestionVerdict(
                verdict="not_reached", evidence="", reason="Only a threshold is chosen."
            ),
        }
    )
    write_report(
        tmp_path,
        REPORT.model_copy(update={"results": [quoted], "headline": headline([quoted])}),
    )
    lines = (tmp_path / "report.md").read_text(encoding="utf-8").splitlines()

    row = r"| 1 | Who is alerted? | **partly** | \| 2 \| 3 \| -1 \| the coordinator "
    row += r"| Names a role \| not a rule. |"
    assert row in lines
    target = "**Target Question:** frequency, qualitative assessment, or a combination? "
    target += "— **not reached**"
    assert target in lines
    assert "- Evidence: —" in lines
