// The side panels: the state behind the debate at the current step. The
// Ledger, the score chart, the Decision Document and the run's stats.
// buildPanels is pure, like buildTimeline; the render functions draw DOM,
// always setting model text as text, never as HTML.

import { renderChart } from "./chart.js";
import { el, ROLE_LABELS, REASON_LABELS } from "./render.js";

const GROUPS = [
  ["scope_in", "In scope"],
  ["scope_out", "Out of scope"],
  ["assumption", "Assumptions"],
  ["success_criterion", "Success criteria"],
];

/** What the panels show once events[0..step] have happened. */
export function buildPanels(events, step) {
  const seen = events.slice(0, step + 1);
  const panels = {
    start: null,
    ledger: null,
    changed: new Set(),
    rounds: [],
    maxScore: 0,
    turns: [],
    decision: null,
    decisionLater: events.some((e) => e.type === "decision_ready"),
  };
  for (const event of events) {
    if (event.type === "round_scored") panels.maxScore = Math.max(panels.maxScore, event.score);
  }
  seen.forEach((event, index) => {
    const current = index === step;
    switch (event.type) {
      case "deliberation_started":
        panels.start = event;
        break;
      case "turn_completed":
        panels.ledger = event.ledger;
        if (current) panels.changed = new Set(event.actions.map((a) => a.split(" ")[1]));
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
      case "terminated": {
        // What the engine does to Challenges still open when it stops.
        const closed = closeOpenChallenges(panels.ledger, event.reason);
        panels.ledger = closed.ledger;
        if (current) panels.changed = closed.changed;
        break;
      }
      case "decision_ready":
        panels.decision = event.document;
        break;
    }
  });
  return panels;
}

/** A satisfied run escalates the open Minor Challenges; any other ending
 * records every open Challenge as contested. */
function closeOpenChallenges(ledger, reason) {
  const changed = new Set();
  if (!ledger) return { ledger, changed };
  const challenges = {};
  for (const [id, challenge] of Object.entries(ledger.challenges ?? {})) {
    let status = challenge.status;
    if (status === "open" && reason !== "satisfied") status = "contested";
    if (status === "open" && challenge.severity === "minor") status = "escalated";
    if (status !== challenge.status) changed.add(id);
    challenges[id] = { ...challenge, status };
  }
  return { ledger: { ...ledger, challenges }, changed };
}

/* The Ledger panel */

export function renderLedger(container, panels) {
  const ledger = panels.ledger;
  if (!ledger) {
    container.replaceChildren(el("p", "panel-empty", "The Ledger fills in with the first turn."));
    return;
  }
  const items = Object.values(ledger.items ?? {});
  const challenges = Object.values(ledger.challenges ?? {});
  const groups = GROUPS.map(([kind, label]) => {
    const members = items.filter((item) => item.kind === kind);
    return members.length ? ledgerGroup(label, members.map((i) => itemRow(i, panels.changed))) : null;
  });
  if (challenges.length) {
    groups.push(ledgerGroup("Challenges", challenges.map((c) => challengeRow(c, panels.changed))));
  }
  container.replaceChildren(...groups.filter(Boolean));
}

function ledgerGroup(label, rows) {
  return el("section", "ledger-group", el("h3", null, label, el("span", "count", rows.length)), el("ul", null, rows));
}

function itemRow(item, changed) {
  const row = el(
    "li",
    `ledger-row status-${item.status}`,
    el("span", "ledger-id", item.id),
    el("span", `chip ${item.status}`, item.status),
    item.answers_challenge ? el("span", "target", `answers ${item.answers_challenge}`) : null,
    el("span", "ledger-text", item.text),
  );
  row.title = item.text;
  if (changed.has(item.id)) row.classList.add("changed");
  return row;
}

function challengeRow(challenge, changed) {
  const row = el(
    "li",
    `ledger-row status-${challenge.status}`,
    el("span", "ledger-id", challenge.id),
    el("span", `chip ${challenge.status}`, challenge.status),
    el("span", `severity ${challenge.severity}`, challenge.severity),
    el("span", "target", `on ${challenge.target ?? challenge.gap}`),
    el("span", "ledger-text", challenge.challenge),
  );
  row.title = challenge.challenge;
  if (changed.has(challenge.id)) row.classList.add("changed");
  return row;
}

/* The chart panel */

export function renderTrajectory(container, panels) {
  renderChart(container, {
    rounds: panels.rounds,
    ceiling: panels.start?.round_ceiling ?? 1,
    maxScore: panels.maxScore,
  });
}

/* The stats panel */

const count = (n) => n.toLocaleString("en-US");
const dollars = (n) => `$${n.toFixed(4)}`;
const seconds = (ms) => `${(ms / 1000).toFixed(1)} s`;

/** Fill the stats table; return a one-line summary for the collapsed panel. */
export function renderStats(container, panels) {
  const total = { prompt: 0, completion: 0, latency: 0, cost: 0 };
  const rows = panels.turns.map((turn) => {
    const u = turn.usage ?? {};
    total.prompt += u.prompt_tokens ?? 0;
    total.completion += u.completion_tokens ?? 0;
    total.latency += u.latency_ms ?? 0;
    total.cost += u.cost ?? 0;
    // The provider prefix is in the tooltip; the narrow column shows the model.
    const model = el("td", "model-name", turn.model.split("/").pop());
    model.title = turn.model;
    return el(
      "tr",
      turn.role,
      el("td", null, turn.round),
      el("td", "role", ROLE_LABELS[turn.role]),
      model,
      el("td", "number", count(u.prompt_tokens ?? 0)),
      el("td", "number", count(u.completion_tokens ?? 0)),
      el("td", "number", seconds(u.latency_ms ?? 0)),
      el("td", "number", dollars(u.cost ?? 0)),
    );
  });
  const totalRow = el(
    "tr",
    "total",
    el("th", null, ""),
    el("th", null, "Turns so far"),
    el("th", null, ""),
    el("th", "number", count(total.prompt)),
    el("th", "number", count(total.completion)),
    el("th", "number", seconds(total.latency)),
    el("th", "number", dollars(total.cost)),
  );
  const footer = [totalRow];
  const run = panels.decision?.run_stats;
  if (run) {
    footer.push(
      el(
        "tr",
        "total run",
        el("th", null, ""),
        el("th", null, "Whole run"),
        el("th", "model-name", "with the Summarizer; wall-clock time"),
        el("th", "number", count(run.prompt_tokens)),
        el("th", "number", count(run.completion_tokens)),
        el("th", "number", seconds(run.duration_ms)),
        el("th", "number", dollars(run.cost)),
      ),
    );
  }
  container.replaceChildren(
    el(
      "table",
      "stats",
      el(
        "thead",
        null,
        el(
          "tr",
          null,
          ["Round", "Agent", "Model", "Tokens in", "Tokens out", "Latency", "Cost"].map((h) =>
            el("th", null, h),
          ),
        ),
      ),
      el("tbody", null, rows),
      el("tfoot", null, footer),
    ),
  );
  const tokens = run ? run.prompt_tokens + run.completion_tokens : total.prompt + total.completion;
  return `${count(tokens)} tokens · ${dollars(run ? run.cost : total.cost)}`;
}

/* The Decision Document tab */

export function renderDecision(container, panels, jumpToEnd) {
  const doc = panels.decision;
  if (!doc) {
    const note = panels.decisionLater
      ? "The Decision Document is written when the Deliberation ends."
      : "This run has no Decision Document: it did not reach the end.";
    const jump = panels.decisionLater ? el("button", "jump", "Jump to the end (End)") : null;
    jump?.addEventListener("click", jumpToEnd);
    container.replaceChildren(el("div", "panel-empty decision-empty", el("p", null, note), jump));
    return;
  }
  container.replaceChildren(
    el(
      "header",
      "doc-header",
      el("div", "eyebrow", "Decision Document"),
      el("h1", null, doc.request),
      el(
        "p",
        `doc-ending ${doc.termination_reason}`,
        el("strong", null, `${REASON_LABELS[doc.termination_reason] ?? doc.termination_reason} after ${doc.rounds} ${doc.rounds === 1 ? "Round" : "Rounds"}. `),
        doc.termination_explanation,
      ),
    ),
    docSection("Summary", el("p", "prose", doc.summary)),
    docSection(
      "Scope",
      el("h3", null, "In scope"),
      entries(doc.scope_in, scopeEntry),
      el("h3", null, "Out of scope"),
      entries(doc.scope_out, scopeEntry),
    ),
    docSection(
      "Assumptions",
      entries(doc.assumptions, (a) => entry(a.id, a.text, el("span", `chip ${a.fate}`, a.fate))),
    ),
    docSection("Success Criteria", entries(doc.success_criteria, (c) => entry(c.id, c.text))),
    docSection(
      "Rejected",
      entries(doc.rejected, (r) => entry(r.id, r.text, null, el("div", "provenance", r.reason))),
    ),
    docSection(
      "Open Questions",
      doc.open_questions.length
        ? el("div", "questions", doc.open_questions.map(openQuestion))
        : el("p", "none", "None."),
    ),
    docSection(
      "Key Tensions",
      doc.key_tensions.length
        ? el("ul", "prose-list", doc.key_tensions.map((t) => el("li", null, t)))
        : el("p", "none", "None."),
    ),
    docSection("Trajectory", trajectoryTable(doc.trajectory)),
    docSection(
      "Confidence Gaps",
      doc.confidence_gaps.length
        ? el("ul", "prose-list", doc.confidence_gaps.map((g) => el("li", null, g)))
        : el("p", "none", "None."),
    ),
    docSection(
      "Run Stats",
      el(
        "p",
        null,
        `${count(doc.run_stats.prompt_tokens)} prompt and ${count(doc.run_stats.completion_tokens)} completion tokens · `,
        `${dollars(doc.run_stats.cost)} · ${seconds(doc.run_stats.duration_ms)}`,
      ),
    ),
  );
}

function docSection(title, ...children) {
  return el("section", "doc-section", el("h2", null, title), children);
}

function entries(list, render) {
  return list.length ? el("ul", "entries", list.map(render)) : el("p", "none", "None.");
}

function entry(id, text, chip = null, extra = null) {
  return el("li", "entry", el("span", "ledger-id", id), chip, el("span", "entry-text", text), extra);
}

function scopeEntry(scope) {
  const p = scope.provenance;
  const history = [`proposed in Round ${p.proposed_round}`];
  if (p.answers_challenge) history.push(`answers ${p.answers_challenge}`);
  for (const c of p.challenged_by) history.push(`challenged by ${c.id} in Round ${c.round}`);
  for (const r of p.revisions) history.push(`revised in Round ${r.round}`);
  return entry(scope.id, scope.text, null, el("div", "provenance", history.join(" · ")));
}

function openQuestion(q) {
  return el(
    "article",
    `question ${q.severity}`,
    el(
      "div",
      "question-head",
      el("span", "ledger-id", q.challenge_id),
      el("span", `severity ${q.severity}`, q.severity),
      q.contested ? el("span", "chip contested", "contested") : el("span", "chip escalated", "escalated"),
    ),
    el("p", "question-text", q.question),
    el("dl", null,
      el("dt", null, "Why it matters"),
      el("dd", null, q.why_it_matters),
      el("dt", null, "Deciding role"),
      el("dd", null, q.deciding_role),
      q.contested ? [el("dt", null, "Proposer's position"), el("dd", null, q.proposer_position ?? "None recorded")] : null,
      q.contested ? [el("dt", null, "Critic's position"), el("dd", null, q.critic_position ?? "None recorded")] : null,
    ),
  );
}

function trajectoryTable(trajectory) {
  const change = (d) => (d === null || d === undefined ? "–" : d > 0 ? `+${d}` : String(d));
  return el(
    "table",
    "stats trajectory",
    el("thead", null, el("tr", null, el("th", null, "Round"), el("th", null, "Disagreement Score"), el("th", null, "Change"))),
    el(
      "tbody",
      null,
      trajectory.map((t) =>
        el("tr", null, el("td", null, t.round), el("td", "number", t.score), el("td", "number", change(t.delta))),
      ),
    ),
  );
}
