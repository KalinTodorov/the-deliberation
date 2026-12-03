// The Eval tab: grade a finished run of an example Feature Request with the
// Grader, as `deliberation eval` grades it, and show each verdict with the
// evidence it quotes. Grading is one paid model call, so it happens only when
// asked; a grade is kept in the run folder and shown again on the next visit.
// Model text is always set as text, never as HTML.

import { getJson } from "./live.js";
import { el } from "./render.js";

const VERDICT_LABELS = { surfaced: "Surfaced", partly: "Partly", missed: "Missed" };

/**
 * Show a run's grade in `container`, with a button to grade it when it can
 * be. `isCurrent` says whether the run is still the one shown, so a slow
 * answer never draws over another run.
 */
export function showGrade(container, runId, isCurrent) {
  const url = `/api/runs/${encodeURIComponent(runId)}/grade`;
  const draw = (...children) => {
    if (isCurrent()) container.replaceChildren(...children);
  };

  async function load() {
    draw(note("Loading the grade…"));
    let grade;
    try {
      grade = await getJson(url);
    } catch (error) {
      draw(note(`Could not load the grade: ${error.message}`));
      return;
    }
    if (!grade.gradable && !grade.grade) return draw(note(grade.reason));
    // A golden run shows its committed grade, and why it is not graded again.
    const actions = grade.gradable ? gradeButton(grade) : el("p", "grade-hint", grade.reason);
    draw(gradeView(grade.grade, actions));
  }

  function gradeButton(grade) {
    const label = grade.grade ? "Grade again" : "Grade this run";
    const button = el("button", "primary", label);
    button.type = "button";
    const hint = el(
      "span",
      "grade-hint",
      grade.available
        ? `One call to ${grade.grader_model}`
        : "Grading is off: the server has no OPENROUTER_API_KEY.",
    );
    button.disabled = !grade.available;
    const error = el("p", "card system failure grade-error");
    error.hidden = true;
    button.addEventListener("click", async () => {
      button.disabled = true;
      button.textContent = "Grading…";
      error.hidden = true;
      try {
        const response = await fetch(url, { method: "POST" });
        const body = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(body.detail ?? `${response.status} ${response.statusText}`);
        draw(gradeView(body, gradeButton({ ...grade, grade: body })));
      } catch (failure) {
        button.disabled = false;
        button.textContent = label;
        error.textContent = `Could not grade the run: ${failure.message}`;
        error.hidden = false;
      }
    });
    return el("div", "grade-actions", el("div", "grade-buttons", button, hint), error);
  }

  load();
}

/** A centred note in place of the tab's content. */
export function note(text) {
  return el("div", "panel-empty decision-empty", el("p", null, text));
}

/** The header, the actions, then the verdicts (or why there are none).
 * `graded` is a kept grade, { grader_model, result }, or null. */
function gradeView(graded, actions) {
  const result = graded?.result ?? null;
  const header = el(
    "header",
    "doc-header",
    el("div", "eyebrow", "Eval"),
    el("h1", null, result ? `Graded against “${result.title}”` : "Not graded yet"),
    el(
      "p",
      "prose",
      "The Grader reads the Decision Document, not the debate, and checks it against the ",
      "Hidden Ambiguities and the Target Question that config/example-requests.md sets for ",
      "this Feature Request. It takes no part in the Deliberation.",
    ),
    actions,
  );
  if (!result) return el("div", null, header);
  if (result.status !== "graded") {
    return el(
      "div",
      null,
      header,
      el("p", "card system failure", el("strong", null, "Grading failed: "), result.error ?? ""),
    );
  }
  return el(
    "div",
    null,
    header,
    summaryView(result, graded.grader_model),
    ambiguitiesView(result),
    targetView(result),
  );
}

function summaryView(result, graderModel) {
  const kinds = result.ambiguities.map((a) => a.verdict);
  const count = (kind) => kinds.filter((k) => k === kind).length;
  const reached = result.target_verdict?.verdict === "reached";
  const cost = result.grading_usage?.cost ?? 0;
  return el(
    "p",
    `grade-summary ${reached ? "reached" : "not-reached"}`,
    el(
      "strong",
      null,
      `${count("surfaced")}/${kinds.length} Hidden Ambiguities surfaced `,
      `(${count("partly")} partly, ${count("missed")} missed) · `,
      `Target Question ${reached ? "reached" : "not reached"}`,
    ),
    ` · graded by ${graderModel} for $${cost.toFixed(4)}`,
  );
}

function ambiguitiesView(result) {
  return el(
    "section",
    "doc-section",
    el("h2", null, "Hidden Ambiguities"),
    el(
      "ol",
      "verdicts",
      result.ambiguities.map((a) =>
        verdictView(a.ambiguity, a.verdict, VERDICT_LABELS[a.verdict] ?? a.verdict, a),
      ),
    ),
  );
}

function targetView(result) {
  const target = result.target_verdict;
  const reached = target.verdict === "reached";
  return el(
    "section",
    "doc-section",
    el("h2", null, "Target Question"),
    el(
      "ol",
      "verdicts",
      verdictView(
        result.target_question,
        reached ? "surfaced" : "missed",
        reached ? "Reached" : "Not reached",
        target,
      ),
    ),
  );
}

/** One verdict: what was looked for, the verdict, its evidence and reason. */
function verdictView(subject, kind, label, verdict) {
  return el(
    "li",
    `verdict ${kind}`,
    el(
      "div",
      "verdict-head",
      el("span", `chip verdict-chip ${kind}`, label),
      el("span", "verdict-subject", subject),
    ),
    verdict.evidence ? el("blockquote", "evidence", verdict.evidence) : null,
    el("p", "verdict-reason", verdict.reason),
  );
}
