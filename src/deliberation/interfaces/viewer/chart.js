// The Disagreement Score chart, drawn as plain SVG: no chart library.
// The x axis runs to the Round Ceiling from the start, so the lines fill in
// Round by Round as a live run progresses rather than rescaling.

const SVG = "http://www.w3.org/2000/svg"; // a namespace name, never fetched

const WIDTH = 560;
const HEIGHT = 300;
const PAD = { top: 18, right: 52, bottom: 42, left: 52 };
const PLOT_W = WIDTH - PAD.left - PAD.right;
const PLOT_H = HEIGHT - PAD.top - PAD.bottom;

function svg(tag, attributes = {}, text = null) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  if (text !== null) node.textContent = text;
  return node;
}

/** A score axis maximum above the highest score, with whole-number ticks:
 * a multiple of 4, since the axis has four gridline steps. */
function scoreMax(scores) {
  return Math.ceil((Math.max(3, ...scores) + 1) / 4) * 4;
}

/**
 * Draw the chart into `container`.
 *   rounds:  the scored Rounds so far, [{ round, score, proposer, critic }]
 *   ceiling: the Round Ceiling, which fixes the x axis
 *   maxScore: the highest score in the run, so the y axis never jumps
 */
export function renderChart(container, { rounds, ceiling, maxScore }) {
  const lastRound = Math.max(ceiling, ...rounds.map((r) => r.round), 1);
  const yMax = scoreMax([maxScore, ...rounds.map((r) => r.score)]);
  const x = (round) =>
    PAD.left + (lastRound === 1 ? PLOT_W / 2 : ((round - 1) / (lastRound - 1)) * PLOT_W);
  const yScore = (score) => PAD.top + PLOT_H - (score / yMax) * PLOT_H;
  const yConfidence = (confidence) => PAD.top + PLOT_H - confidence * PLOT_H;

  const chart = svg("svg", {
    viewBox: `0 0 ${WIDTH} ${HEIGHT}`,
    role: "img",
    class: "chart",
    "aria-label": chartDescription(rounds),
  });

  // Gridlines and the two y axes: score on the left, Confidence on the right.
  for (let step = 0; step <= 4; step += 1) {
    const y = PAD.top + PLOT_H - (step / 4) * PLOT_H;
    chart.append(
      svg("line", { x1: PAD.left, x2: PAD.left + PLOT_W, y1: y, y2: y, class: "grid" }),
      svg("text", { x: PAD.left - 10, y: y + 5, class: "tick score-tick" }, String((yMax * step) / 4)),
      svg("text", { x: PAD.left + PLOT_W + 10, y: y + 5, class: "tick confidence-tick" }, (step / 4).toFixed(2)),
    );
  }
  for (let round = 1; round <= lastRound; round += 1) {
    chart.append(
      svg("text", { x: x(round), y: HEIGHT - PAD.bottom + 22, class: "tick round-tick" }, String(round)),
    );
  }
  chart.append(
    svg("text", { x: PAD.left + PLOT_W / 2, y: HEIGHT - 4, class: "axis-label" }, "Round"),
  );

  // Confidence first, so the score line is drawn on top.
  chart.append(
    series(rounds.map((r) => [x(r.round), yConfidence(r.proposer)]), "proposer"),
    series(rounds.map((r) => [x(r.round), yConfidence(r.critic)]), "critic"),
    series(rounds.map((r) => [x(r.round), yScore(r.score)]), "score"),
  );
  for (const r of rounds) {
    chart.append(svg("text", { x: x(r.round), y: yScore(r.score) - 12, class: "point-label" }, String(r.score)));
  }

  container.replaceChildren(chart);
}

function series(points, name) {
  const group = svg("g", { class: `series ${name}` });
  if (points.length > 1) {
    group.append(svg("polyline", { points: points.map((p) => p.join(",")).join(" ") }));
  }
  for (const [cx, cy] of points) group.append(svg("circle", { cx, cy, r: name === "score" ? 6 : 4.5 }));
  return group;
}

function chartDescription(rounds) {
  if (!rounds.length) return "Disagreement Score chart: no Round scored yet";
  const scores = rounds.map((r) => `Round ${r.round}: ${r.score}`).join(", ");
  return `Disagreement Score by Round. ${scores}`;
}
