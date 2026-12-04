// Live mode: start a Deliberation from the browser and follow its events as
// they arrive. The events feed the same timeline as a replay. Server and
// preset text is always set as text, never as HTML.

import { el, ROLE_LABELS } from "./render.js";

/** The events that end a run's stream. */
export const FINAL_EVENTS = new Set(["decision_ready", "run_failed"]);

/**
 * Follow a run's server-sent event stream, calling onEvent for each event and
 * onEnd once the run has ended. The server replays every earlier event to a
 * new subscriber, so after the browser reconnects the events already seen are
 * skipped. Returns a function that stops following.
 */
export function followRun(runId, { onEvent, onEnd }) {
  const source = new EventSource(`/api/runs/${encodeURIComponent(runId)}/stream`);
  let seen = 0; // events passed on so far
  let received = 0; // events received on the current connection
  const end = (event) => {
    source.close(); // or EventSource reconnects and the run streams again
    onEvent(event);
    onEnd();
  };
  source.addEventListener("open", () => {
    received = 0;
  });
  source.addEventListener("message", (message) => {
    received += 1;
    if (received <= seen) return;
    seen += 1;
    const event = JSON.parse(message.data);
    if (FINAL_EVENTS.has(event.type)) end(event);
    else onEvent(event);
  });
  source.addEventListener("error", () => {
    // EventSource retries a dropped connection by itself (a restarted server
    // replays the run); CLOSED means the server refused the stream outright.
    if (source.readyState !== EventSource.CLOSED) return;
    end({ type: "run_failed", error: "the demo server refused the run's event stream" });
  });
  return () => source.close();
}

/**
 * The "Live run" dialog: preset chips and a request box. When the server has
 * no API key the form is disabled and says why. onStarted receives the new
 * run's ID and its Feature Request.
 */
export async function setupLauncher({ dialog, openButton, onStarted }) {
  const form = dialog.querySelector("form");
  const request = dialog.querySelector("#request");
  const presetsNode = dialog.querySelector("#presets");
  const notice = dialog.querySelector("#live-off");
  const models = dialog.querySelector("#live-models");
  const modelSets = dialog.querySelector("#model-sets");
  const modelSetOptions = dialog.querySelector("#model-set-options");
  const picks = {
    proposer: dialog.querySelector("#pick-proposer"),
    critic: dialog.querySelector("#pick-critic"),
  };
  const error = dialog.querySelector("#launch-error");
  const start = dialog.querySelector("#launch");

  const showError = (text) => {
    error.textContent = text;
    error.hidden = !text;
  };

  const cancel = dialog.querySelector("#cancel");
  cancel.addEventListener("click", () => dialog.close());
  request.addEventListener("input", () => {
    for (const chip of presetsNode.children) chip.setAttribute("aria-pressed", "false");
  });

  const [status, presets] = await Promise.all([getJson("/api/status"), getJson("/api/presets")]);
  // With model sets configured the presenter picks one (the first is
  // preselected), then a Proposer and a Critic from its lists; without, the
  // run uses the configured models, listed.
  const sets = Object.entries(status.model_sets ?? {});
  const choices = status.model_choices ?? {};
  const fillPicks = (setName) => {
    for (const [role, select] of Object.entries(picks)) {
      const models = choices[setName]?.[role] ?? [status.model_sets[setName][role]];
      select.replaceChildren(...models.map((model) => new Option(model, model)));
      select.disabled = models.length < 2;
    }
  };
  modelSets.hidden = !sets.length;
  models.textContent = sets.length ? "" : modelsLine(status.models);
  modelSetOptions.replaceChildren(
    ...sets.map(([name, setModels], index) => {
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "model-set";
      radio.value = name;
      radio.checked = index === 0;
      radio.addEventListener("change", () => fillPicks(name));
      const label = name[0].toUpperCase() + name.slice(1);
      return el(
        "label",
        "model-set",
        radio,
        el("span", "model-set-name", label),
        el("span", "model-set-models", modelsLine({ summarizer: setModels.summarizer })),
      );
    }),
  );
  if (sets.length) fillPicks(sets[0][0]);
  presetsNode.replaceChildren(
    ...presets.map((preset) => {
      const chip = el("button", "preset", preset.title);
      chip.type = "button";
      chip.setAttribute("aria-pressed", "false");
      chip.addEventListener("click", () => {
        request.value = preset.request;
        for (const other of presetsNode.children) other.setAttribute("aria-pressed", "false");
        chip.setAttribute("aria-pressed", "true");
        start.focus();
      });
      return chip;
    }),
  );

  const available = status.live_available;
  notice.hidden = available;
  openButton.classList.toggle("off", !available);
  openButton.title = available ? "Start a live run (N)" : "Live runs are off: the server has no API key";
  for (const control of form.querySelectorAll("textarea, .preset, #launch, #model-sets")) {
    control.disabled = !available;
  }
  openButton.addEventListener("click", () => open());

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = request.value.trim();
    if (!text) return showError("Type a Feature Request or pick an example.");
    showError("");
    start.disabled = true;
    start.textContent = "Starting…";
    try {
      const response = await fetch("/api/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(launchBody(text, form.elements["model-set"]?.value, picks)),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) return showError(refusal(response, body));
      dialog.close();
      onStarted(body.run_id, text);
    } catch (failure) {
      showError(`Could not reach the demo server: ${failure.message}`);
    } finally {
      start.disabled = false;
      start.textContent = "Start";
    }
  });

  function open() {
    showError("");
    dialog.showModal();
    (available ? request : cancel).focus();
  }
  return { open };
}

/** The POST /api/runs body: the request and, with a model set, the picked models. */
function launchBody(request, modelSet, picks) {
  if (!modelSet) return { request, model_set: null };
  const models = Object.fromEntries(
    Object.entries(picks).map(([role, select]) => [role, select.value]),
  );
  return { request, model_set: modelSet, models };
}

/** "Proposer: a · Critic: b · Summarizer: c" for a role-to-model mapping. */
function modelsLine(models) {
  return Object.entries(models ?? {})
    .map(([role, model]) => `${ROLE_LABELS[role] ?? role}: ${model}`)
    .join(" · ");
}

/** Why the server refused to start a run, in one sentence. */
function refusal(response, body) {
  // FastAPI sends a string for our own refusals and a list for a validation error.
  if (typeof body.detail === "string") return body.detail;
  if (response.status === 422) return "The Feature Request must be 1 to 4000 characters.";
  return `The server refused the run (${response.status} ${response.statusText}).`;
}

export async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status} ${response.statusText}`);
  return response.json();
}
