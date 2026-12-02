// The timeline model: a run's events, up to the current step, arranged for
// display. Pure: no DOM and no fetching, so a live view can reuse it (ticket 09).

/**
 * Arrange events[0..step] into the header, Rounds and ending.
 * Every entry keeps the index of the event it shows, so the view can mark
 * the current step.
 */
export function buildTimeline(events, step) {
  const timeline = { start: null, rounds: [], ending: null, decisionReady: null, failure: null };
  const rounds = new Map();
  const roundFor = (number) => {
    if (!rounds.has(number)) {
      const round = { number, proposer: [], critic: [], after: [], score: null };
      rounds.set(number, round);
      timeline.rounds.push(round);
    }
    return rounds.get(number);
  };

  events.slice(0, step + 1).forEach((event, index) => {
    switch (event.type) {
      case "deliberation_started":
        timeline.start = { ...event, index };
        break;
      case "turn_completed":
        roundFor(event.round)[event.role].push({ kind: "turn", index, ...turnEntry(event) });
        break;
      case "rule_violation": {
        // A violation is reported just before the turn it belongs to, so it
        // is the Proposer's until the Proposer has spoken in this Round.
        const round = roundFor(event.round);
        const role = round.proposer.some((e) => e.kind === "turn") ? "critic" : "proposer";
        round[role].push({ kind: "violation", index, rule: event.kind, detail: event.detail });
        break;
      }
      case "signal_rejected":
        roundFor(event.round).after.push({ kind: "signal_rejected", index, reasons: event.reasons });
        break;
      case "round_scored":
        roundFor(event.round).score = { index, ...event };
        break;
      case "terminated":
        timeline.ending = { index, ...event };
        break;
      case "decision_ready":
        timeline.decisionReady = { index, document: event.document };
        break;
      case "run_failed":
        timeline.failure = { index, error: event.error };
        break;
    }
  });
  return timeline;
}

/** A turn with each action resolved against the Ledger snapshot it produced. */
function turnEntry(event) {
  const items = event.ledger?.items ?? {};
  const challenges = event.ledger?.challenges ?? {};
  const actions = event.actions.map((action) => {
    const [verb, id] = action.split(" ");
    const challenge = challenges[id];
    const item = items[id];
    // A dropped Challenge never entered the Ledger; its rule violation says why.
    const dropped = verb === "dropped" ? "not admitted to the Ledger (see the rule violation)" : "";
    return {
      verb,
      id,
      text: challenge?.challenge ?? item?.text ?? dropped,
      severity: verb === "new" ? challenge?.severity ?? null : null,
      target: verb === "new" ? challenge?.target ?? challenge?.gap ?? null : null,
    };
  });
  return {
    role: event.role,
    message: event.message,
    confidence: event.confidence,
    confidenceReason: event.confidence_reason,
    actions,
  };
}
