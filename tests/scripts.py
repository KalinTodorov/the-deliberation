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
        "title": "Primary contact per country and ministry",
        "summary": "Agreed a primary-contact scope with a reassignment rule.",
        "key_decisions": ["One primary contact per country and ministry (S1)."],
        "key_tensions": [
            {
                "challenge_id": "C3",
                "critic": "Ministries often have several equally important contacts.",
                "proposer": "Separate loan and grant leads show one contact cannot hold.",
            },
            {"challenge_id": "C99", "critic": "Invented.", "proposer": "Must not appear."},
        ],
        "delivery_notes": ["S1 does not say which date counts as last confirmed."],
        "open_questions": [
            {"challenge_id": "C2", "question": "Who backs up a coordinator on leave?"},
            {"challenge_id": "C1", "question": "Resolved, must not appear."},
            {"challenge_id": "C99", "question": "Invented, must not appear."},
        ],
    },
]


# -- builders for the shorter path scripts ------------------------------------


def proposer(
    *responses: dict[str, Any], new_items: list[dict[str, Any]] | None = None, message: str
) -> dict[str, Any]:
    return {
        "responses": list(responses),
        "new_items": new_items or [],
        "message": message,
        "confidence": confidence(),
    }


def critic(
    *verdicts: dict[str, Any],
    new_challenges: list[dict[str, Any]] | None = None,
    message: str,
    satisfied: bool = False,
) -> dict[str, Any]:
    return {
        "verdicts": list(verdicts),
        "new_challenges": new_challenges or [],
        "message": message,
        "satisfied": satisfied,
        "confidence": confidence(),
    }


def item(kind: str, text: str) -> dict[str, Any]:
    return {"kind": kind, "text": text}


def respond(
    challenge_id: str, action: str, argument: str, replacement: str | None = None
) -> dict[str, Any]:
    response = {"challenge_id": challenge_id, "action": action, "argument": argument}
    if replacement is not None:
        response["replacement"] = replacement
    return response


def verdict(challenge_id: str, action: str, note: str = "Noted.") -> dict[str, Any]:
    return {"challenge_id": challenge_id, "action": action, "note": note}


def raise_challenge(target: str, severity: str, challenge: str) -> dict[str, Any]:
    return {
        "target": target,
        "severity": severity,
        "challenge": challenge,
        "scenario": f"Scenario for: {challenge}",
        "resolution_hint": f"Resolve: {challenge}",
    }


OPENING = proposer(
    new_items=[
        item("scope_in", "Record one primary contact per country and ministry"),
        item("assumption", "Regional coordinators maintain the records"),
    ],
    message="Opening proposal.",
)
SUMMARY: dict[str, Any] = {
    "title": "A title",
    "summary": "A summary.",
    "key_tensions": [],
    "open_questions": [],
}


# A Satisfaction Signal in Round 1 is rejected and the Deliberation continues;
# the signal is valid in Round 2.
SIGNAL_REJECTED_IN_ROUND_1: list[dict[str, Any]] = [
    OPENING,
    critic(
        new_challenges=[raise_challenge("A1", "minor", "Coordinators lack time.")],
        message="Looks fine already.",
        satisfied=True,
    ),
    proposer(respond("C1", "defend", "Coordinators own relationships."), message="Defended A1."),
    critic(verdict("C1", "resolve"), message="Satisfied.", satisfied=True),
    SUMMARY,
]

# The Critic signals in Round 2 while raising a new minor Challenge, C2: the
# signal is rejected so the Proposer can answer C2, and Round 3 ends satisfied.
SIGNAL_REJECTED_WHILE_ASKING: list[dict[str, Any]] = [
    OPENING,
    critic(
        new_challenges=[raise_challenge("S1", "minor", "What happens when the contact leaves?")],
        message="One gap.",
    ),
    proposer(respond("C1", "defend", "The record is reviewed every quarter."), message="Defended."),
    critic(
        verdict("C1", "resolve"),
        new_challenges=[raise_challenge("A1", "minor", "Coordinators lack time.")],
        message="Satisfied, with one more question.",
        satisfied=True,
    ),
    proposer(respond("C2", "defend", "Coordinators own relationships."), message="Defended A1."),
    critic(verdict("C2", "resolve"), message="Satisfied.", satisfied=True),
    SUMMARY,
]

# A Satisfaction Signal in Round 2 is rejected because C1 and C2 are still
# open and blocking; both are resolved in Round 3 and the signal is valid.
SIGNAL_REJECTED_WHILE_BLOCKING_OPEN: list[dict[str, Any]] = [
    OPENING,
    critic(
        new_challenges=[
            raise_challenge("S1", "blocking", "What happens when the contact leaves?"),
            raise_challenge("A1", "blocking", "Coordinators lack time."),
        ],
        message="Two blocking challenges.",
    ),
    proposer(
        respond("C1", "defend", "The record is reviewed every quarter."),
        respond(
            "C2",
            "revise",
            "A deputy shares the load.",
            replacement="Regional coordinators and their deputies maintain the records",
        ),
        message="Defended S1, revised A1.",
    ),
    critic(
        verdict("C1", "maintain", "Quarterly is too slow."),
        verdict("C2", "maintain", "Deputies are not funded."),
        message="Satisfied, I think.",
        satisfied=True,
    ),
    proposer(
        respond(
            "C1",
            "revise",
            "A change trigger keeps the record current.",
            replacement="Record one primary contact per country and ministry, "
            "reassigned within 5 days of a role change",
        ),
        respond("C2", "defend", "Deputies already exist in every region."),
        message="Revised S1, defended A1.",
    ),
    critic(
        verdict("C1", "resolve"),
        verdict("C2", "resolve"),
        message="Satisfied.",
        satisfied=True,
    ),
    SUMMARY,
]

# Round 1 raises C1 (blocking, S1) and C2 (minor, A1). Rounds 2 and 3 only
# defend and maintain, so two quiet Rounds end it as a Stalemate in Round 3.
STALEMATE: list[dict[str, Any]] = [
    OPENING,
    critic(
        new_challenges=[
            raise_challenge("S1", "blocking", "What happens when the contact leaves?"),
            raise_challenge("A1", "minor", "Coordinators lack time."),
        ],
        message="Two challenges.",
    ),
    proposer(
        respond("C1", "defend", "Departures are rare."),
        respond("C2", "defend", "Coordinators own relationships."),
        message="Defending both.",
    ),
    critic(
        verdict("C1", "maintain", "Departures follow every election."),
        verdict("C2", "maintain", "Twelve countries each."),
        message="Maintained.",
    ),
    proposer(
        respond("C1", "defend", "HR tells us within a week of any departure."),
        respond("C2", "defend", "Workload is already budgeted."),
        message="Still defending both.",
    ),
    critic(
        verdict("C1", "maintain", "HR does not cover ministries."),
        verdict("C2", "maintain", "The budget assumes six countries."),
        message="Still maintained.",
    ),
    SUMMARY,
]

# With a Round Ceiling of 3, every Round changes the Ledger (a new item), so
# neither a signal nor a Stalemate ends it: the ceiling does, with C1 open.
CEILING_OF_3: list[dict[str, Any]] = [
    OPENING,
    critic(
        new_challenges=[raise_challenge("A1", "blocking", "Coordinators lack time.")],
        message="One blocking challenge.",
    ),
    proposer(
        respond("C1", "defend", "Coordinators own relationships."),
        new_items=[item("scope_out", "Automatic discovery of contacts from email")],
        message="Defended A1, added X1.",
    ),
    critic(verdict("C1", "maintain", "Twelve countries each."), message="Maintained."),
    proposer(
        respond("C1", "defend", "Workload is already budgeted."),
        new_items=[item("success_criterion", "A coordinator finds the contact in 10 seconds")],
        message="Defended A1, added SC1.",
    ),
    critic(verdict("C1", "maintain", "The budget assumes six countries."), message="Maintained."),
    SUMMARY,
]

# Output that fails the Critic's schema: no Confidence.
INVALID_CRITIC_TURN: dict[str, Any] = {"verdicts": [], "message": "I forgot my Confidence."}

# The Round 1 Critic turn is invalid once, then the retry recovers and the
# Deliberation goes on to the valid signal in Round 2.
INVALID_ONCE_THEN_RECOVERS: list[dict[str, Any]] = [
    SATISFIED_IN_ROUND_2[0],
    INVALID_CRITIC_TURN,
    *SATISFIED_IN_ROUND_2[1:],
]

# The Round 1 Critic turn is invalid twice: the run aborts.
INVALID_TWICE: list[dict[str, Any]] = [OPENING, INVALID_CRITIC_TURN, INVALID_CRITIC_TURN]
