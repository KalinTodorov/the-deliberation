"""A complete Deliberation through the LLM port, ending on a valid
Satisfaction Signal in Round 2 (ticket 02)."""

from deliberation.domain.decision import DecisionDocument
from deliberation.domain.events import Usage
from fakes import RecordingSink, ScriptedLlm, run_scripted
from scripts import REQUEST, SATISFIED_IN_ROUND_2, SYSTEM_CONTEXT

USAGE_PER_CALL = Usage(prompt_tokens=100, completion_tokens=20, cost=0.001)


def run_satisfied() -> tuple[DecisionDocument, RecordingSink, ScriptedLlm]:
    sink = RecordingSink()
    document, llm = run_scripted(SATISFIED_IN_ROUND_2, sink, usage=USAGE_PER_CALL)
    return document, sink, llm


def test_events_follow_the_rounds_and_end_on_the_decision():
    _, sink, _ = run_satisfied()
    assert sink.types == [
        "deliberation_started",
        "turn_completed",
        "turn_completed",
        "round_scored",
        "turn_completed",
        "turn_completed",
        "round_scored",
        "terminated",
        "decision_ready",
    ]
    terminated = sink.events[-2]
    assert terminated.type == "terminated"
    assert terminated.reason == "satisfied"
    assert terminated.round == 2


def test_document_records_termination_trajectory_and_confidence_gaps():
    document, _, _ = run_satisfied()
    assert document.termination_reason == "satisfied"
    assert document.rounds == 2
    assert [(p.round, p.score, p.delta) for p in document.trajectory] == [(1, 5, None), (2, 1, -4)]
    assert len(document.confidence_gaps) == 1
    assert "Critic Confidence 0.80" in document.confidence_gaps[0]


def test_assumption_fates_follow_the_challenges_against_them():
    document, _, _ = run_satisfied()
    assert {a.id: a.fate for a in document.assumptions} == {
        "A1": "withdrawn",  # conceded to C3
        "A2": "escalated",  # defended, but C2 was escalated at the conclusion
        "A3": "accepted",  # never challenged
    }


def test_scope_in_and_out_carry_their_provenance():
    document, _, _ = run_satisfied()
    s1, s2 = document.scope_in
    assert s1.id == "S1"
    assert s1.text.endswith("within 5 days of a role change")
    assert s1.provenance.proposed_round == 1
    assert [(c.id, c.round) for c in s1.provenance.challenged_by] == [("C1", 1)]
    assert [(r.round, r.text) for r in s1.provenance.revisions] == [(2, s1.text)]
    assert s1.provenance.answers_challenge is None

    # An item added to answer a Challenge says which one.
    assert (s2.id, s2.provenance.proposed_round, s2.provenance.answers_challenge) == (
        "S2",
        2,
        "C2",
    )

    [x1] = document.scope_out
    assert (x1.id, x1.provenance.challenged_by, x1.provenance.revisions) == ("X1", [], [])


def test_run_stats_add_up_the_usage_of_every_call():
    document, _, llm = run_satisfied()
    assert len(llm.calls) == 5  # two Rounds of two turns, then the Summarizer
    assert document.run_stats.prompt_tokens == 500
    assert document.run_stats.completion_tokens == 100
    assert round(document.run_stats.cost, 6) == 0.005


def test_each_debate_briefing_carries_context_request_ledger_and_the_other_turn():
    _, _, llm = run_satisfied()
    proposer_1, critic_1, proposer_2, critic_2, _ = (c.briefing for c in llm.calls)

    for briefing in (proposer_1, critic_1, proposer_2, critic_2):
        assert SYSTEM_CONTEXT in briefing
        assert REQUEST in briefing

    # The opening Proposal has no Critic turn to answer.
    assert "Critic's latest turn" not in proposer_1

    # The Critic sees the Ledger with its new IDs and the Proposer's turn.
    assert "S1" in critic_1
    assert "Record one primary contact per country and ministry" in critic_1
    assert "Proposer's latest turn" in critic_1
    assert "Opening proposal: a primary contact per country and ministry." in critic_1

    # The Proposer sees the full Challenges it must answer, not only their text.
    assert "Critic's latest turn" in proposer_2
    assert "A delegate changes ministry mid-mission." in proposer_2
    assert "Define who reassigns the contact and when." in proposer_2

    # The Critic sees the Proposer's arguments.
    assert "Coordinators already own country relationships today." in critic_2


def test_summarizer_sees_the_full_transcript_and_the_final_ledger():
    _, _, llm = run_satisfied()
    summarizer = llm.calls[-1].briefing
    assert "Termination Reason: satisfied" in summarizer
    assert "escalated" in summarizer  # the final Ledger, after C2 was escalated
    for line in (
        "A delegate changes ministry mid-mission.",  # Round 1 Critic
        "Coordinators already own country relationships today.",  # Round 2 Proposer
        "Workload still unclear.",  # Round 2 Critic
    ):
        assert line in summarizer


def test_open_questions_come_from_the_ledger_not_the_summarizer():
    document, _, _ = run_satisfied()
    [question] = document.open_questions  # drafts for C1 (resolved) and C99 are ignored
    assert question.challenge_id == "C2"
    assert question.severity == "minor"
    assert question.question == "Who backs up a coordinator on leave?"  # the matching draft
    assert question.why_it_matters == "One coordinator covers twelve countries."
    assert question.deciding_role == "the product owner"
    assert not question.contested
    [tension] = document.key_tensions  # the tension keyed to the invented C99 is dropped
    assert tension.challenge_id == "C3"
    assert tension.target == "A1"
    assert tension.outcome == "Resolved: the Proposer conceded; A1 withdrawn"


def test_rejected_items_say_which_challenge_removed_them_and_why():
    document, _, _ = run_satisfied()
    [rejected] = document.rejected
    assert rejected.id == "A1"
    assert rejected.text == "Each ministry has exactly one primary contact"
    assert rejected.reason == (
        "Conceded to C3: Separate loan and grant leads show one contact per ministry cannot hold."
    )
