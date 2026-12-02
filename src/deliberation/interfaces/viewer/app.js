// Current-state mode: pick a run and see it as it stands. A replay opens on
// the finished debate; a live run fills in as events arrive and keeps the
// newest turn in view. Turn cards are compact: clicking a turn's message
// expands it, and clicking a Ledger ID (on an action or a Ledger row) selects
// it, expanding and highlighting every place it appears. The Eval tab grades
// a finished run of an example Feature Request when asked.
//   D                 the Decision Document tab, or back to the debate
//   E                 the Eval tab, or back to the debate
//   L                 show or hide the side panels
//   N                 start a live run

import { showGrade } from "./eval.js";
import { FINAL_EVENTS, followRun, getJson, setupLauncher } from "./live.js";
import { renderDecision, renderLedger, renderStats, renderTrajectory } from "./panels.js";
import { REASON_LABELS, renderTimeline } from "./render.js";
import { buildPanels, buildTimeline, nextWriter } from "./timeline.js";

// How long a live stream must be quiet before the turn it waits on is shown.
// The events that end a Round arrive together, so a Round the ending
// overtakes is never shown as being written.
const QUIET_MS = 400;

const $ = (id) => document.getElementById(id);
const picker = $("run-picker");
const timelineNode = $("timeline");
const debateTab = $("tab-debate");
const decisionTab = $("tab-decision");
const decisionNode = $("decision");
const evalTab = $("tab-eval");
const evalNode = $("eval");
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
// the runs opened, so a slow load can tell it was overtaken. `selected` is
// the one selected Ledger ID, or null; `expanded` holds the keys of the
// turns whose message is shown in full. Both survive new live events.
const state = {
  runs: [],
  events: [],
  selected: null,
  expanded: new Set(),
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
  stopFollowing();
  const opened = ++state.opened;
  resetView();
  showEvalNote("Loading the run…"); // never the previous run's grade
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
  render();
  timelineNode.scrollTop = 0; // a replay opens at the top of the debate
  showGrade(evalNode, runId, () => opened === state.opened);
}

/** Show a run as it happens. The stream starts with every earlier event, so
 * this also picks up a run that is already under way. */
function followLive(runId, request) {
  stopFollowing();
  const opened = ++state.opened;
  resetView();
  const shown = () => opened === state.opened; // not overtaken by another run
  const events = [];
  state.events = events;
  selectRun(runId, request);
  showTab("debate");
  showMessage("Starting the Deliberation…");
  showEvalNote("The run can be graded once its Decision Document is ready.");
  liveBadge.hidden = false;
  state.following = followRun(runId, {
    onEvent(event) {
      if (!shown()) return;
      events.push(event);
      waitForQuiet();
      showLatest();
    },
    async onEnd() {
      if (!shown()) return;
      state.following = null;
      liveBadge.hidden = true;
      await loadRuns().catch(() => {}); // the finished run, ready to replay
      // A run that failed before its folder was written is never listed.
      if (!shown()) return;
      selectRun(runId, request ?? events[0]?.request);
      showGrade(evalNode, runId, shown);
    },
  });
}

/** Hide the "is writing" placeholder until the live stream pauses, then
 * show whose turn the run is waiting on. */
function waitForQuiet() {
  clearTimeout(state.quietTimer);
  state.quiet = false;
  state.quietTimer = setTimeout(() => {
    state.quiet = true;
    if (state.following) showLatest();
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

/** Draw the run's current state: every event so far and, once a live stream
 * has paused, the turn it waits on. Returns the element to keep in view. */
function render() {
  // Redrawing replaces the elements, so the keyboard focus is carried over.
  const focused = document.activeElement?.dataset?.focus;
  const writing = state.following && state.quiet ? nextWriter(state.events) : null;
  const timeline = buildTimeline(state.events, writing);
  const latest = renderTimeline(timelineNode, timeline);
  renderPanels();
  applyView();
  if (focused) document.querySelector(`[data-focus="${CSS.escape(focused)}"]`)?.focus({ preventScroll: true });
  return latest;
}

/** Keep the newest turn in view, unless the presenter is reading: an ID is
 * selected or a turn is expanded, and the view must not jump away from it. */
function showLatest() {
  const latest = render();
  const reading = state.selected !== null || state.expanded.size > 0;
  if (!reading) latest?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function resetView() {
  state.selected = null;
  state.expanded.clear();
}

/** Mark the expanded turns and every action and Ledger row carrying the
 * selected ID. Only classes and ARIA states change, so it is cheap. */
function applyView() {
  for (const toggle of document.querySelectorAll("[data-turn]")) {
    const expanded = state.expanded.has(toggle.dataset.turn);
    toggle.closest(".turn").classList.toggle("expanded", expanded);
    toggle.setAttribute("aria-expanded", String(expanded));
  }
  for (const node of document.querySelectorAll("[data-ledger-id]")) {
    const selected = node.dataset.ledgerId === state.selected;
    node.classList.toggle("selected", selected);
    node.querySelector("[data-select]").setAttribute("aria-pressed", String(selected));
  }
}

/** Select a Ledger ID, or clear it if it is the one already selected. */
function select(id) {
  state.selected = state.selected === id ? null : id;
  applyView();
  scrollToSelectedRow();
}

/** Bring the selected ID's Ledger row into view, if the panels are shown. */
function scrollToSelectedRow() {
  if (state.selected === null || panelsNode.hidden) return;
  ledgerNode
    .querySelector(`[data-ledger-id="${CSS.escape(state.selected)}"]`)
    ?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function toggleTurn(key) {
  if (!state.expanded.delete(key)) state.expanded.add(key);
  applyView();
}

/** Clicks on a turn's message or a Ledger ID, in the debate or the Ledger.
 * They are buttons, so Enter and Space reach here too. */
function onViewClick(event) {
  const button = event.target.closest("button[data-turn], button[data-select]");
  if (!button) return;
  if (button.dataset.turn) toggleTurn(button.dataset.turn);
  else select(button.dataset.select);
}

function renderPanels() {
  const panels = buildPanels(state.events);
  renderTrajectory(chartNode, panels);
  renderLedger(ledgerNode, panels);
  statsSummary.textContent = renderStats(statsNode, panels);
  renderDecision(decisionNode, panels);
  decisionTab.classList.toggle("ready", panels.decision !== null);
}

const TABS = {
  debate: [debateTab, timelineNode],
  decision: [decisionTab, decisionNode],
  eval: [evalTab, evalNode],
};

/** Show the "debate", "decision" or "eval" tab. */
function showTab(shown) {
  for (const [name, [tab, panel]] of Object.entries(TABS)) {
    tab.setAttribute("aria-selected", String(name === shown));
    panel.hidden = name !== shown;
  }
}

const toggleTab = () => showTab(decisionNode.hidden ? "decision" : "debate");
const toggleEval = () => showTab(evalNode.hidden ? "eval" : "debate");

function showEvalNote(text) {
  const note = document.createElement("p");
  note.textContent = text;
  const box = document.createElement("div");
  box.className = "panel-empty decision-empty";
  box.append(note);
  evalNode.replaceChildren(box);
}

function togglePanels() {
  panelsNode.hidden = !panelsNode.hidden;
  panelsButton.setAttribute("aria-pressed", String(!panelsNode.hidden));
  scrollToSelectedRow();
}

function showMessage(text) {
  const note = document.createElement("p");
  note.className = "empty";
  note.textContent = text;
  timelineNode.replaceChildren(note);
  showTab("debate");
}

const KEYS = {
  d: toggleTab,
  D: toggleTab,
  e: toggleEval,
  E: toggleEval,
  l: togglePanels,
  L: togglePanels,
};

document.addEventListener("keydown", (event) => {
  // Form controls keep their own keys, and so does the live-run dialog.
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
  picker.blur(); // hand the keys back to the shortcuts
});
window.addEventListener("hashchange", () => {
  const runId = decodeURIComponent(location.hash.slice(1));
  if (runId && runId !== picker.value) openRun(runId);
});
debateTab.addEventListener("click", () => showTab("debate"));
decisionTab.addEventListener("click", () => showTab("decision"));
evalTab.addEventListener("click", () => showTab("eval"));
panelsButton.addEventListener("click", togglePanels);
timelineNode.addEventListener("click", onViewClick);
ledgerNode.addEventListener("click", onViewClick);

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
