// Draws a timeline (see timeline.js) as DOM. Agent and model text is always
// set as text, never as HTML, so nothing a model writes can inject markup.

export const ROLE_LABELS = { proposer: "Proposer", critic: "Critic", summarizer: "Summarizer" };

export const REASON_LABELS = {
  satisfied: "Satisfied",
  stalemate: "Stalemate",
  ceiling: "Round Ceiling reached",
};

const VIOLATION_LABELS = {
  unknown_id: "Unknown ID",
  unanswered_challenge: "Unanswered Challenge",
  closed_challenge: "Closed Challenge",
  no_target: "Nothing to revise",
  no_change: "Revision without change",
  weak_concession: "Weak concession",
  challenge_dropped: "Challenge dropped",
};

/** A new element with a class and children (strings become text). */
export function el(tag, className, ...children) {
  // Children may be nested arrays (a mapped list); null and false are skipped.
  const node = document.createElement(tag);
  if (className) node.className = className;
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

/** Replace the container's contents; return the element to keep in view:
 * the newest entry — the writing placeholder while a live run waits, else the
 * latest card or banner. Not the whole Round: a Round taller than the
 * scrollport would scroll to its top and hide the newest turn. */
export function renderTimeline(container, timeline) {
  const parts = [];
  let latest = null;
  if (timeline.start) parts.push(startView(timeline.start));
  for (const round of timeline.rounds) {
    const view = roundView(round);
    parts.push(view.section);
    latest = view.latest ?? latest;
  }
  if (timeline.ending) {
    latest = endingView(timeline.ending);
    parts.push(latest);
  }
  if (timeline.summarizing) {
    latest = writingView("summarizer");
    parts.push(latest);
  }
  if (timeline.decisionReady) {
    latest = el("div", "card system decision-ready", el("strong", null, "Decision Document ready"));
    parts.push(latest);
  }
  if (timeline.failure) {
    latest = el(
      "div",
      "card system failure",
      el("div", "card-label", "Run failed"),
      el("p", "message", timeline.failure.error),
    );
    parts.push(latest);
  }
  container.replaceChildren(...parts);
  return latest ?? parts.at(-1) ?? null;
}

/** The turn a live run is waiting on: "Critic is writing...". */
function writingView(role) {
  const dots = el("span", "dots", el("span"), el("span"), el("span"));
  dots.setAttribute("aria-hidden", "true");
  return el(
    "div",
    `card turn ${role} writing`,
    el("div", "card-label", ROLE_LABELS[role]),
    el("p", "message", `${ROLE_LABELS[role]} is writing`, dots),
  );
}

function startView(start) {
  const models = Object.entries(start.models ?? {}).map(([role, model]) =>
    el("span", "model", `${ROLE_LABELS[role] ?? role}: ${model}`),
  );
  return el(
    "section",
    "start",
    el("div", "eyebrow", "Feature Request"),
    el("h1", "request", start.request),
    el("div", "models", models, el("span", "model", `Round Ceiling: ${start.round_ceiling}`)),
  );
}

/** The Round's section and its newest entry, in display order: the Proposer's
 * column, the Critic's, then the cards that follow the Round's score. */
function roundView(round) {
  const header = el("h2", "round-divider", el("span", null, `Round ${round.number}`));
  const after = round.after.map((entry) => signalRejectedView(entry));
  if (round.score) {
    const score = round.score;
    header.append(
      el("span", "round-score", `Disagreement Score ${score.score}`, deltaView(score.delta)),
    );
    for (const gap of score.confidence_gaps) {
      after.push(el("div", "card system gap", el("strong", null, "Confidence gap: "), gap));
    }
  }
  const entries = [];
  const column = (role) =>
    el(
      "div",
      `column ${role}`,
      round[role].map((entry) => {
        const node =
          entry.kind === "writing"
            ? writingView(entry.role)
            : entry.kind === "turn"
              ? turnView(entry)
              : violationView(entry);
        entries.push(node);
        return node;
      }),
    );
  const columns = el("div", "columns", column("proposer"), column("critic"));
  entries.push(...after);
  return {
    section: el("section", "round", header, columns, after.length ? el("div", "after", after) : null),
    latest: entries.at(-1) ?? null,
  };
}

function deltaView(delta) {
  if (delta === null || delta === undefined) return null;
  if (delta === 0) return el("span", "delta flat", " (no change)");
  const direction = delta < 0 ? "down" : "up";
  return el("span", `delta ${direction}`, ` ${delta < 0 ? "▼" : "▲"} ${Math.abs(delta)}`);
}

/** A compact turn card: a header line, the message cut to two lines and one
 * line per action. The message is a button that expands the turn (see
 * app.js); each action is a button that selects its Ledger ID. */
function turnView(turn) {
  const toggle = el(
    "button",
    "message-toggle",
    el("span", "message", turn.message),
    el("span", "confidence-reason", turn.confidenceReason),
  );
  toggle.type = "button";
  toggle.dataset.turn = turn.key;
  toggle.dataset.focus = turn.key;
  toggle.setAttribute("aria-expanded", "false");
  return el(
    "article",
    `card turn ${turn.role}`,
    el(
      "div",
      "card-label",
      el("span", null, ROLE_LABELS[turn.role]),
      el("span", "card-meta", `Round ${turn.round} · Confidence ${turn.confidence.toFixed(2)}`),
    ),
    toggle,
    turn.actions.length
      ? el("ul", "actions", turn.actions.map((action, i) => actionView(action, `${turn.key}-${i}`)))
      : null,
  );
}

function actionView(action, key) {
  return selectableRow(
    `action ${action.verb}`,
    action.id,
    key,
    el("span", "verb", action.verb),
    el("span", "ledger-id", action.id),
    action.severity ? el("span", `severity ${action.severity}`, action.severity) : null,
    action.target ? el("span", "target", `on ${action.target}`) : null,
    action.text ? el("span", "line-text", action.text) : null,
  );
}

/** A list row carrying a Ledger ID: one line, a button that selects the ID
 * (see app.js). `focus` names the button, so a redraw can keep its focus. */
export function selectableRow(className, id, focus, ...children) {
  const line = el("button", "select-line", ...children);
  line.type = "button";
  line.dataset.focus = focus;
  line.dataset.select = id;
  line.setAttribute("aria-pressed", "false");
  const row = el("li", className, line);
  row.dataset.ledgerId = id;
  return row;
}

function violationView(violation) {
  return el(
    "div",
    "card system violation",
    el(
      "div",
      "card-label",
      `Rule violation · ${VIOLATION_LABELS[violation.rule] ?? violation.rule.replaceAll("_", " ")}`,
    ),
    el("p", "message", violation.detail),
  );
}

function signalRejectedView(rejection) {
  return el(
    "div",
    "card system rejected",
    el("div", "card-label", "Satisfaction Signal rejected"),
    el("ul", "reasons", rejection.reasons.map((reason) => el("li", null, reason))),
  );
}

function endingView(ending) {
  return el(
    "section",
    `banner ${ending.reason}`,
    el("div", "eyebrow", `Ended after Round ${ending.round}`),
    el("h2", null, REASON_LABELS[ending.reason] ?? ending.reason),
    el("p", null, ending.explanation),
  );
}
