// Presenter mode: pick a run, then step through its events one at a time.
//   → Space PageDown  next        ← PageUp  previous
//   Home / End        first / last event
//   P                 auto-play on or off
//   D                 the Decision Document tab, or back to the debate
//   L                 show or hide the side panels
//   N                 start a live run

import { FINAL_EVENTS, followRun, getJson, setupLauncher } from "./live.js";
import { renderDecision, renderLedger, renderStats, renderTrajectory } from "./panels.js";
import { REASON_LABELS, renderTimeline } from "./render.js";
import { buildPanels, buildTimeline } from "./timeline.js";

const BASE_DELAY_MS = 3000; // one event per 3 s at 1× speed

const $ = (id) => document.getElementById(id);
const picker = $("run-picker");
const timelineNode = $("timeline");
const scrubber = $("scrubber");
const progress = $("progress");
const playButton = $("play");
const speed = $("speed");
const debateTab = $("tab-debate");
const decisionTab = $("tab-decision");
const decisionNode = $("decision");
const panelsNode = $("panels");
const panelsButton = $("toggle-panels");
const chartNode = $("chart");
const ledgerNode = $("ledger");
const statsNode = $("stats");
const statsSummary = $("stats-summary");
const liveBadge = $("live-badge");
const launcherDialog = $("launcher");

// `following` stops the live stream of the run being shown, if there is one.
const state = { runs: [], events: [], step: 0, timer: null, following: null };

// What the server's own stream adds to a trace that never ended.
const INTERRUPTED = { type: "run_failed", error: "the run was interrupted before it ended" };

function runLabel(run) {
  const request = run.request.length > 70 ? `${run.request.slice(0, 69)}…` : run.request;
  const outcome = run.outcome[0].toUpperCase() + run.outcome.slice(1);
  const ending = REASON_LABELS[run.termination_reason] ?? outcome;
  return `${request} · ${ending} · ${run.rounds} ${run.rounds === 1 ? "Round" : "Rounds"}`;
}

async function loadRuns() {
  const runs = await getJson("/api/runs");
  state.runs = runs;
  const groups = [
    ["Golden runs", runs.filter((r) => r.golden)],
    ["Local runs", runs.filter((r) => !r.golden)],
  ];
  picker.replaceChildren();
  for (const [label, members] of groups) {
    if (!members.length) continue;
    const group = document.createElement("optgroup");
    group.label = label;
    for (const run of members) group.append(new Option(runLabel(run), run.id));
    picker.append(group);
  }
  return runs;
}

async function openRun(runId) {
  stopPlaying();
  stopFollowing();
  let events;
  try {
    events = await getJson(`/api/runs/${encodeURIComponent(runId)}/trace`);
  } catch (error) {
    showMessage(`Could not load the run: ${error.message}`);
    return;
  }
  const run = state.runs.find((r) => r.id === runId);
  const ended = FINAL_EVENTS.has(events.at(-1)?.type);
  if (!ended && run?.outcome !== "interrupted") return followLive(runId); // still running
  if (!ended) events.push(INTERRUPTED);
  state.events = events;
  selectRun(runId);
  showTab("debate");
  goTo(0);
}

/** Show a run as it happens. The stream starts with every earlier event, so
 * this also picks up a run that is already under way. */
function followLive(runId) {
  stopPlaying();
  stopFollowing();
  state.events = [];
  selectRun(runId);
  showTab("debate");
  goTo(0);
  showMessage("Starting the Deliberation…");
  liveBadge.hidden = false;
  const events = state.events;
  state.following = followRun(runId, {
    onEvent(event) {
      // Follow new events unless the presenter has stepped back to narrate.
      const atLatest = state.step >= state.events.length - 1;
      state.events.push(event);
      if (atLatest) goTo(state.events.length - 1);
      else showProgress();
    },
    async onEnd() {
      state.following = null;
      liveBadge.hidden = true;
      await loadRuns().catch(() => {}); // the finished run, ready to replay
      if (state.events === events) selectRun(runId); // unless another run was opened since
    },
  });
}

function stopFollowing() {
  state.following?.();
  state.following = null;
  liveBadge.hidden = true;
}

/** Point the picker and the URL at a run. A run too new to be listed gets an
 * entry of its own until the list is next loaded. */
function selectRun(runId, request) {
  if (![...picker.options].some((option) => option.value === runId)) {
    const group = document.createElement("optgroup");
    group.label = "Live run";
    group.append(new Option(request ? `${request} · Running` : runId, runId));
    picker.prepend(group);
  }
  picker.value = runId;
  history.replaceState(null, "", `#${runId}`);
}

async function startLive(runId, request) {
  await loadRuns().catch(() => {});
  selectRun(runId, request);
  followLive(runId);
}

function goTo(step) {
  const last = state.events.length - 1;
  state.step = Math.min(Math.max(step, 0), Math.max(last, 0));
  const current = renderTimeline(timelineNode, buildTimeline(state.events, state.step), state.step);
  current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  renderPanels();
  showProgress();
  if (state.step >= last) stopPlaying();
}

function showProgress() {
  scrubber.max = Math.max(state.events.length - 1, 0);
  scrubber.value = state.step;
  progress.textContent = state.events.length ? `${state.step + 1} / ${state.events.length}` : "0 / 0";
}

function renderPanels() {
  const panels = buildPanels(state.events, state.step);
  renderTrajectory(chartNode, panels);
  renderLedger(ledgerNode, panels);
  statsSummary.textContent = renderStats(statsNode, panels);
  renderDecision(decisionNode, panels, last);
  decisionTab.classList.toggle("ready", panels.decision !== null);
}

/** Show the "debate" or the "decision" tab. */
function showTab(tab) {
  const decision = tab === "decision";
  debateTab.setAttribute("aria-selected", String(!decision));
  decisionTab.setAttribute("aria-selected", String(decision));
  timelineNode.hidden = decision;
  decisionNode.hidden = !decision;
}

const toggleTab = () => showTab(decisionNode.hidden ? "decision" : "debate");

function togglePanels() {
  panelsNode.hidden = !panelsNode.hidden;
  panelsButton.setAttribute("aria-pressed", String(!panelsNode.hidden));
}

const next = () => goTo(state.step + 1);
const previous = () => goTo(state.step - 1);
const first = () => goTo(0);
const last = () => goTo(state.events.length - 1);

function scheduleNext() {
  state.timer = setTimeout(() => {
    next();
    if (state.timer !== null) scheduleNext();
  }, BASE_DELAY_MS / Number(speed.value));
}

function startPlaying() {
  if (state.step >= state.events.length - 1) first(); // replay from the top
  playButton.textContent = "⏸ Pause";
  playButton.setAttribute("aria-pressed", "true");
  scheduleNext();
}

function stopPlaying() {
  clearTimeout(state.timer);
  state.timer = null;
  playButton.textContent = "▶ Play";
  playButton.setAttribute("aria-pressed", "false");
}

const togglePlaying = () => (state.timer === null ? startPlaying() : stopPlaying());

function showMessage(text) {
  const note = document.createElement("p");
  note.className = "empty";
  note.textContent = text;
  timelineNode.replaceChildren(note);
  showTab("debate");
}

// PageUp and PageDown are what a presentation clicker sends.
const KEYS = {
  ArrowRight: next,
  " ": next,
  PageDown: next,
  ArrowLeft: previous,
  PageUp: previous,
  Home: first,
  End: last,
  p: togglePlaying,
  P: togglePlaying,
  d: toggleTab,
  D: toggleTab,
  l: togglePanels,
  L: togglePanels,
};

document.addEventListener("keydown", (event) => {
  // Form controls keep their own keys (the picker and scrubber use arrows),
  // and so does the live-run dialog.
  if (event.target.closest("select, input, textarea") || event.ctrlKey || event.metaKey) return;
  if (launcherDialog.open) return;
  if (event.key === "n" || event.key === "N") {
    event.preventDefault();
    launcher?.open();
    return;
  }
  const action = KEYS[event.key];
  if (!action || !state.events.length) return;
  event.preventDefault();
  action();
});

picker.addEventListener("change", () => {
  openRun(picker.value);
  picker.blur(); // hand the arrow keys back to stepping
});
window.addEventListener("hashchange", () => {
  const runId = decodeURIComponent(location.hash.slice(1));
  if (runId && runId !== picker.value) openRun(runId);
});
scrubber.addEventListener("input", () => goTo(Number(scrubber.value)));
// A clicked control gives focus back, so Space steps rather than re-clicking it.
document.addEventListener("click", (event) => event.target.closest("button")?.blur());
scrubber.addEventListener("change", () => scrubber.blur());
playButton.addEventListener("click", togglePlaying);
debateTab.addEventListener("click", () => showTab("debate"));
decisionTab.addEventListener("click", () => showTab("decision"));
panelsButton.addEventListener("click", togglePanels);
$("first").addEventListener("click", first);
$("previous").addEventListener("click", previous);
$("next").addEventListener("click", next);
$("last").addEventListener("click", last);
speed.addEventListener("change", () => {
  if (state.timer !== null) {
    stopPlaying();
    startPlaying();
  }
});

let launcher = null;
setupLauncher({ dialog: launcherDialog, openButton: $("open-launcher"), onStarted: startLive })
  .then((ready) => (launcher = ready))
  .catch((error) => {
    const button = $("open-launcher");
    button.disabled = true;
    button.title = `Live runs are unavailable: ${error.message}`;
  });

try {
  const runs = await loadRuns();
  const wanted = decodeURIComponent(location.hash.slice(1));
  const first = runs.find((r) => r.id === wanted) ?? runs[0];
  if (first) await openRun(first.id);
  else showMessage("No runs yet. Golden runs live in runs/samples/; start one with `deliberation run`.");
} catch (error) {
  showMessage(`Could not reach the demo server: ${error.message}`);
}
