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
import { buildPanels, buildTimeline, nextWriter } from "./timeline.js";

const BASE_DELAY_MS = 3000; // one event per 3 s at 1× speed
// How long a live stream must be quiet before the turn it waits on is shown.
// The events that end a Round arrive together, so a Round the ending
// overtakes is never shown as being written.
const QUIET_MS = 400;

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

// `following` stops the live stream of the run being shown, if there is one;
// `quiet` holds once that stream has paused (see QUIET_MS); `opened` counts
// the runs opened, so a slow load can tell it was overtaken.
const state = {
  runs: [],
  events: [],
  step: 0,
  timer: null,
  following: null,
  quiet: false,
  quietTimer: null,
  opened: 0,
};
let launcher = null; // the live-run dialog, once the server's status is known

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
  const opened = ++state.opened;
  let events;
  try {
    events = await getJson(`/api/runs/${encodeURIComponent(runId)}/trace`);
  } catch (error) {
    if (opened === state.opened) showMessage(`Could not load the run: ${error.message}`);
    return;
  }
  if (opened !== state.opened) return; // another run was opened meanwhile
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
function followLive(runId, request) {
  stopPlaying();
  stopFollowing();
  const opened = ++state.opened;
  const shown = () => opened === state.opened; // not overtaken by another run
  const events = [];
  state.events = events;
  selectRun(runId, request);
  showTab("debate");
  goTo(0);
  showMessage("Starting the Deliberation…");
  liveBadge.hidden = false;
  state.following = followRun(runId, {
    onEvent(event) {
      if (!shown()) return;
      // Follow new events unless the presenter has stepped back to narrate.
      const atLatest = state.step >= events.length - 1;
      events.push(event);
      waitForQuiet();
      if (atLatest) goTo(events.length - 1);
      else showProgress();
    },
    async onEnd() {
      if (!shown()) return;
      state.following = null;
      liveBadge.hidden = true;
      await loadRuns().catch(() => {}); // the finished run, ready to replay
      // A run that failed before its folder was written is never listed.
      if (shown()) selectRun(runId, request ?? events[0]?.request);
    },
  });
}

/** Hide the "is writing" placeholder until the live stream pauses, then
 * show it if the presenter is still on the latest step. */
function waitForQuiet() {
  clearTimeout(state.quietTimer);
  state.quiet = false;
  state.quietTimer = setTimeout(() => {
    state.quiet = true;
    if (state.following && state.step >= state.events.length - 1) goTo(state.step);
  }, QUIET_MS);
}

function stopFollowing() {
  state.following?.();
  state.following = null;
  clearTimeout(state.quietTimer);
  state.quiet = false;
  liveBadge.hidden = true;
}

/** Point the picker and the URL at a run. A run the list doesn't hold yet
 * gets an entry of its own, labelled with its request, until the next load. */
function selectRun(runId, request) {
  if (![...picker.options].some((option) => option.value === runId)) {
    const group = document.createElement("optgroup");
    group.label = "Live run";
    group.append(new Option(request || runId, runId));
    picker.prepend(group);
  }
  picker.value = runId;
  history.replaceState(null, "", `#${runId}`);
}

async function startLive(runId, request) {
  await loadRuns().catch(() => {});
  followLive(runId, request);
}

function goTo(step) {
  const last = state.events.length - 1;
  state.step = Math.min(Math.max(step, 0), Math.max(last, 0));
  // A live run at its latest event shows whose turn is being written.
  const live = state.following && state.quiet && state.step >= last;
  const writing = live ? nextWriter(state.events) : null;
  const timeline = buildTimeline(state.events, state.step, writing);
  const current = renderTimeline(timelineNode, timeline, state.step);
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
  if (event.target.closest("select, input, textarea") || event.ctrlKey || event.metaKey || event.altKey) return;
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

const launcherButton = $("open-launcher");
setupLauncher({ dialog: launcherDialog, openButton: launcherButton, onStarted: startLive })
  .then((ready) => (launcher = ready))
  .catch((error) => {
    launcherButton.disabled = true;
    launcherButton.title = `Live runs are unavailable: ${error.message}`;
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
