// Draws the side panels (see buildPanels in timeline.js) as DOM: the Ledger,
// the score chart, the run's stats and the Decision Document. Model text is
// always set as text, never as HTML.

import { renderChart } from "./chart.js";
import { el, ROLE_LABELS, REASON_LABELS, selectable } from "./render.js";

const GROUPS = [
  ["scope_in", "In scope"],
  ["scope_out", "Out of scope"],
  ["assumption", "Assumptions"],
  ["success_criterion", "Success criteria"],
];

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
  const link = item.answers_challenge ? el("span", "target", `answers ${item.answers_challenge}`) : null;
  return ledgerRow(item, item.text, changed, link);
}

function challengeRow(challenge, changed) {
  return ledgerRow(
    challenge,
    challenge.challenge,
    changed,
    el("span", `severity ${challenge.severity}`, challenge.severity),
    el("span", "target", `on ${challenge.target ?? challenge.gap}`),
  );
}

/** One Ledger entry on one line: its ID, status chip, any tags, and its text
 * cut short until the row is selected (see app.js). */
function ledgerRow(entry, text, changed, ...tags) {
  const line = el(
    "button",
    "select-line",
    el("span", "ledger-id", entry.id),
    el("span", `chip ${entry.status}`, entry.status),
    tags,
    el("span", "line-text ledger-text", text),
  );
  line.type = "button";
  line.title = text;
  line.dataset.focus = `ledger-${entry.id}`;
  const row = selectable(el("li", `ledger-row status-${entry.status}`, line), entry.id, line);
  if (changed.has(entry.id)) row.classList.add("changed");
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

export function renderDecision(container, panels) {
  const doc = panels.decision;
  if (!doc) {
    const note = panels.failed
      ? "This run has no Decision Document: it failed before the end."
      : "The Decision Document is written when the Deliberation ends.";
    container.replaceChildren(el("div", "panel-empty decision-empty", el("p", null, note)));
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
      orNone(doc.open_questions, (list) => el("div", "questions", list.map(openQuestion))),
    ),
    docSection("Key Tensions", bullets(doc.key_tensions)),
    docSection("Trajectory", trajectoryTable(doc.trajectory)),
    docSection("Confidence Gaps", bullets(doc.confidence_gaps)),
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

/** The list drawn by `draw`, or "None." for an empty one. */
function orNone(list, draw) {
  return list.length ? draw(list) : el("p", "none", "None.");
}

const entries = (list, render) => orNone(list, () => el("ul", "entries", list.map(render)));
const bullets = (lines) =>
  orNone(lines, () => el("ul", "prose-list", lines.map((line) => el("li", null, line))));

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
