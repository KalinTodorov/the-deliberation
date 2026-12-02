// The view models: a run's events, up to the current step, arranged for
// display, as the debate timeline and as the side panels' state. Pure: no DOM
// and no fetching, so a live view can reuse them (ticket 09).

/**
 * Who a running Deliberation is waiting on once these events have happened:
 * { role, round }, or null when no one is writing (before the start, while a
 * Round is being scored, and after the run has ended). The service asks the
 * Proposer, then the Critic, each Round, and the Summarizer once it ends.
 */
export function nextWriter(events) {
  let writer = null;
  for (const event of events) {
    switch (event.type) {
      case "deliberation_started":
        writer = { role: "proposer", round: 1 };
        break;
      case "turn_completed":
        // After the Critic the Round is scored, and only then is it known
        // whether another Round follows.
        writer = event.role === "proposer" ? { role: "critic", round: event.round } : null;
        break;
      case "round_scored":
        writer = { role: "proposer", round: event.round + 1 };
        break;
      case "terminated":
        writer = { role: "summarizer", round: event.round };
        break;
      case "decision_ready":
      case "run_failed":
        writer = null;
        break;
    }
  }
  return writer;
}

/**
 * Arrange events[0..step] into the header, Rounds and ending, with a
 * placeholder for `writing` (see nextWriter), the turn a live run waits on.
 * Every entry keeps the index of the event it shows, so the view can mark
 * the current step.
 */
export function buildTimeline(events, step, writing = null) {
  const timeline = {
    start: null,
    rounds: [],
    ending: null,
    decisionReady: null,
    failure: null,
    summarizing: false,
  };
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
  if (writing?.role === "summarizer") timeline.summarizing = true;
  else if (writing) {
    // A Round the writer opens is pending until its first event arrives.
    if (!rounds.has(writing.round)) roundFor(writing.round).pending = true;
    roundFor(writing.round)[writing.role].push({ kind: "writing", role: writing.role });
  }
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

/**
 * What the side panels show once events[0..step] have happened: the latest
 * Ledger snapshot and what the current step changed in it, the scored Rounds,
 * each turn's usage and, once written, the Decision Document.
 */
export function buildPanels(events, step) {
  const panels = {
    start: null,
    ledger: null,
    changed: new Set(),
    rounds: [],
    maxScore: 0,
    turns: [],
    decision: null,
    failed: false,
  };
  // A replay knows its highest score up front, so the axis never rescales;
  // a live run's axis grows only when a score outgrows it.
  for (const event of events) {
    if (event.type === "round_scored") panels.maxScore = Math.max(panels.maxScore, event.score);
  }
  events.slice(0, step + 1).forEach((event, index) => {
    const showLedger = (ledger) => {
      if (index === step) panels.changed = changedIds(panels.ledger, ledger);
      panels.ledger = ledger;
    };
    switch (event.type) {
      case "deliberation_started":
        panels.start = event;
        break;
      case "turn_completed":
        showLedger(event.ledger);
        panels.turns.push({
          round: event.round,
          role: event.role,
          model: panels.start?.models?.[event.role] ?? "",
          usage: event.usage,
        });
        break;
      case "round_scored":
        panels.rounds.push({
          round: event.round,
          score: event.score,
          proposer: event.proposer_confidence,
          critic: event.critic_confidence,
        });
        break;
      case "terminated":
        // The Ledger with open Challenges closed (escalated or contested).
        // A trace written before the event carried it keeps the last snapshot.
        if (event.ledger?.items) showLedger(event.ledger);
        break;
      case "decision_ready":
        panels.decision = event.document;
        break;
      case "run_failed":
        panels.failed = true;
        break;
    }
  });
  return panels;
}

/** The IDs of the items and Challenges that differ between two snapshots. */
function changedIds(before, after) {
  const changed = new Set();
  for (const kind of ["items", "challenges"]) {
    const old = before?.[kind] ?? {};
    for (const [id, entry] of Object.entries(after?.[kind] ?? {})) {
      if (JSON.stringify(old[id]) !== JSON.stringify(entry)) changed.add(id);
    }
  }
  return changed;
}
