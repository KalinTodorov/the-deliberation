"""Scripted conversations for the LLM port, one per path (SPEC, Testing Decisions)."""

from typing import Any

REQUEST = "We need a better way to track who is the right person to contact in each country."
SYSTEM_CONTEXT = "A Government CRM used in Operations and Country Engagement."


def confidence(score: float = 0.6, reason: str = "steady") -> dict[str, Any]:
    return {"score": score, "reason": reason}


# A valid Satisfaction Signal in Round 2.
# Round 1: the Proposer opens with S1, X1, A1, A2, A3, SC1. The Critic raises
#   C1 (blocking, S1), C2 (minor, A2) and C3 (blocking, A1), at a Confidence
#   that contradicts the open Blocking Challenges.
# Round 2: the Proposer revises S1 (C1), defends A2 (C2), concedes A1 (C3) and
#   adds S2 to answer C2.
#   The Critic resolves C1 and C3, maintains C2 and signals satisfaction, so C2
#   is escalated automatically.
SATISFIED_IN_ROUND_2: list[dict[str, Any]] = [
    {  # Round 1 Proposer
        "responses": [],
        "new_items": [
            {"kind": "scope_in", "text": "Record one primary contact per country and ministry"},
            {"kind": "scope_out", "text": "Automatic discovery of contacts from email"},
            {"kind": "assumption", "text": "Each ministry has exactly one primary contact"},
            {"kind": "assumption", "text": "Regional coordinators maintain the records"},
            {"kind": "assumption", "text": "Contact records are visible to all project teams"},
            {"kind": "success_criterion", "text": "A coordinator finds the contact in 10 seconds"},
        ],
        "message": "Opening proposal: a primary contact per country and ministry.",
        "confidence": confidence(0.7, "concrete opening scope"),
    },
    {  # Round 1 Critic
        "verdicts": [],
        "new_challenges": [
            {
                "target": "S1",
                "severity": "blocking",
                "challenge": "What happens to the primary contact when the person leaves?",
                "scenario": "A delegate changes ministry mid-mission.",
                "resolution_hint": "Define who reassigns the contact and when.",
            },
            {
                "target": "A2",
                "severity": "minor",
                "challenge": "Coordinators may not have time to maintain records.",
                "scenario": "One coordinator covers twelve countries.",
                "resolution_hint": "Name a backup maintainer.",
            },
            {
                "target": "A1",
                "severity": "blocking",
                "challenge": "Ministries often have several equally important contacts.",
                "scenario": "A finance ministry has separate leads for loans and grants.",
                "resolution_hint": "Allow more than one contact per ministry.",
            },
        ],
        "message": "Three challenges on contact lifecycle and ownership.",
        "satisfied": False,
        "confidence": confidence(0.8, "fixable gaps"),
    },
    {  # Round 2 Proposer
        "responses": [
            {
                "challenge_id": "C1",
                "action": "revise",
                "argument": "A reassignment rule keeps the record current when people move.",
                "replacement": "Record one primary contact per country and ministry, "
                "reassigned by the coordinator within 5 days of a role change",
            },
            {
                "challenge_id": "C2",
                "action": "defend",
                "argument": "Coordinators already own country relationships today.",
            },
            {
                "challenge_id": "C3",
                "action": "concede",
                "argument": "Separate loan and grant leads show one contact per ministry "
                "cannot hold.",
            },
        ],
        "new_items": [
            {
                "kind": "scope_in",
                "text": "A deputy coordinator maintains records while the coordinator is away",
                "answers_challenge": "C2",
            }
        ],
        "message": "Revised S1, defended A2, conceded A1, added S2 for C2.",
        "confidence": confidence(0.7, "scope tightened"),
    },
    {  # Round 2 Critic
        "verdicts": [
            {"challenge_id": "C1", "action": "resolve", "note": "The rule closes the gap."},
            {"challenge_id": "C2", "action": "maintain", "note": "Workload still unclear."},
            {"challenge_id": "C3", "action": "resolve", "note": "Conceded."},
        ],
        "new_challenges": [],
        "message": "Satisfied; the coordinator workload goes to humans.",
        "satisfied": True,
        "confidence": confidence(0.7, "only a minor point left"),
    },
    {  # Summarizer
        "summary": "Agreed a primary-contact scope with a reassignment rule.",
        "key_tensions": [
            "Critic: 'Ministries often have several equally important contacts.'",
        ],
        "open_questions": [
            {"challenge_id": "C2", "question": "Who backs up a coordinator on leave?"},
            {"challenge_id": "C1", "question": "Resolved, must not appear."},
            {"challenge_id": "C99", "question": "Invented, must not appear."},
        ],
    },
]
