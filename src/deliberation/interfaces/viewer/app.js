// Presenter mode: pick a run, then step through its events one at a time.
//   → Space PageDown  next        ← PageUp  previous
//   Home / End        first / last event
//   P                 auto-play on or off

import { renderTimeline } from "./render.js";
import { buildTimeline } from "./timeline.js";

const BASE_DELAY_MS = 3000; // one event per 3 s at 1× speed

const $ = (id) => document.getElementById(id);
const picker = $("run-picker");
const timelineNode = $("timeline");
const scrubber = $("scrubber");
const progress = $("progress");
const playButton = $("play");
const speed = $("speed");

const state = { events: [], step: 0, timer: null };

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status} ${response.statusText}`);
  return response.json();
}

function runLabel(run) {
  const request = run.request.length > 70 ? `${run.request.slice(0, 69)}…` : run.request;
  const ending = run.termination_reason ?? run.outcome;
  return `${request} · ${ending} · ${run.rounds} ${run.rounds === 1 ? "Round" : "Rounds"}`;
}

async function loadRuns() {
  const runs = await getJson("/api/runs");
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
  try {
    state.events = await getJson(`/api/runs/${encodeURIComponent(runId)}/trace`);
  } catch (error) {
    showMessage(`Could not load the run: ${error.message}`);
    return;
  }
  picker.value = runId;
  history.replaceState(null, "", `#${runId}`);
  scrubber.max = Math.max(state.events.length - 1, 0);
  goTo(0);
}

function goTo(step) {
  const last = state.events.length - 1;
  state.step = Math.min(Math.max(step, 0), Math.max(last, 0));
  const current = renderTimeline(timelineNode, buildTimeline(state.events, state.step), state.step);
  current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  scrubber.value = state.step;
  progress.textContent = `${state.step + 1} / ${state.events.length}`;
  if (state.step >= last) stopPlaying();
}

function scheduleNext() {
  state.timer = setTimeout(() => {
    goTo(state.step + 1);
    if (state.timer !== null) scheduleNext();
  }, BASE_DELAY_MS / Number(speed.value));
}

function startPlaying() {
  if (state.step >= state.events.length - 1) goTo(0); // replay from the top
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
}

const KEYS = {
  ArrowRight: () => goTo(state.step + 1),
  " ": () => goTo(state.step + 1),
  PageDown: () => goTo(state.step + 1),
  ArrowLeft: () => goTo(state.step - 1),
  PageUp: () => goTo(state.step - 1),
  Home: () => goTo(0),
  End: () => goTo(state.events.length - 1),
  p: togglePlaying,
  P: togglePlaying,
};

document.addEventListener("keydown", (event) => {
  // Form controls keep their own keys (the picker and scrubber use arrows).
  if (event.target.closest("select, input, textarea") || event.ctrlKey || event.metaKey) return;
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
$("first").addEventListener("click", () => goTo(0));
$("previous").addEventListener("click", () => goTo(state.step - 1));
$("next").addEventListener("click", () => goTo(state.step + 1));
$("last").addEventListener("click", () => goTo(state.events.length - 1));
speed.addEventListener("change", () => {
  if (state.timer !== null) {
    stopPlaying();
    startPlaying();
  }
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
