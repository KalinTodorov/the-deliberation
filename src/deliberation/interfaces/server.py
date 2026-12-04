"""The HTTP demo server (SPEC, HTTP demo server): the API the viewer builds on.

A Deliberation started here happens in a background thread and writes the
same run folder as the CLI. Its live stream follows the run's event log; any other run
is streamed from its trace file, so live and replay are the same data.

The LLM client is made by an injected factory, so tests run the server with
the scripted fake LLM and never need an API key or the network.
"""

import json
import logging
import mimetypes
import threading
from collections.abc import AsyncIterator, Callable, Iterator, Sequence
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.responses import Response
from starlette.types import Scope

from deliberation.application.evaluation import FinishedRun
from deliberation.application.ports import LlmClient
from deliberation.domain.evaluation import Expectation, RunGrade, find_expectation
from deliberation.domain.events import FINAL_EVENT_TYPES, RunFailed
from deliberation.infrastructure.inputs import (
    FilePromptRepository,
    load_presets,
    read_system_context,
)
from deliberation.infrastructure.live_log import LiveEventLog
from deliberation.infrastructure.run_folder import (
    find_run,
    is_run_id,
    is_sample,
    list_runs,
    new_run_folder,
    read_finished_run,
    read_grade,
    read_trace,
    trace_lines,
    write_grade,
)
from deliberation.infrastructure.settings import API_KEY_VARIABLE, Settings
from deliberation.interfaces.composition import grade_run, run_deliberation

log = logging.getLogger(__name__)

# The viewer: plain HTML, CSS and JavaScript modules, served as they are.
VIEWER_DIR = Path(__file__).parent / "viewer"


class _RevalidatedFiles(StaticFiles):
    """Static files the browser must revalidate (cheaply, by ETag) before
    reuse. Without it a browser may keep a module from before an update and
    mix it with new ones, and an ES import of a missing export breaks the page."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


class StartRun(BaseModel):
    request: str = Field(min_length=1, max_length=4000)
    # One of the configured model sets; none means the configured models.
    model_set: str | None = None
    # A Proposer or Critic model picked from the model set's list.
    models: dict[str, str] = {}


class _Ungradable(Exception):
    """Why a run cannot be graded from the viewer."""


def _sse(event_json: str) -> str:
    return f"data: {event_json}\n\n"


def create_app(
    *,
    settings: Settings,
    api_key: str | None,
    runs_dir: Path,
    presets_dir: Path,
    llm_factory: Callable[[str], LlmClient],
    expectations: Sequence[Expectation] = (),
    clock: Callable[[], datetime] = datetime.now,
) -> FastAPI:
    """Prompts and the System Context are read now, so a setup problem stops
    the server at start-up rather than failing the first run. A finished run
    of one of the ``expectations`` (the example Feature Requests) can be
    graded from the viewer, as an Eval grades it."""
    prompts = FilePromptRepository(settings.prompts)
    system_context = read_system_context(settings.system_context)
    live: dict[str, LiveEventLog] = {}
    live_lock = threading.Lock()
    app = FastAPI(title="The Deliberation Engine")

    def run_folder(run_id: str) -> Path:
        if not is_run_id(run_id):
            raise HTTPException(400, f"'{run_id}' is not a run ID")
        folder = find_run(runs_dir, run_id)
        if folder is None:
            raise HTTPException(404, f"No run {run_id}")
        return folder

    def live_log(run_id: str) -> LiveEventLog | None:
        with live_lock:
            return live.get(run_id)

    def in_progress() -> set[str]:
        with live_lock:
            return {run_id for run_id, events in live.items() if not events.finished}

    @app.get("/api/status")
    def status() -> dict[str, object]:
        return {
            "live_available": api_key is not None,
            "models": settings.engine.models(),
            "model_sets": settings.model_sets,
            "model_choices": settings.model_choices,
        }

    @app.get("/api/presets")
    def presets() -> list[dict[str, str]]:
        return [asdict(p) for p in load_presets(presets_dir)]

    @app.get("/api/runs")
    def runs() -> list[dict[str, Any]]:
        return [asdict(r) for r in list_runs(runs_dir, in_progress())]

    @app.get("/api/runs/{run_id}/trace")
    def trace(run_id: str) -> list[dict[str, Any]]:
        events = live_log(run_id)
        if events is not None:  # answers even before the run's trace file exists
            return [e.model_dump(mode="json") for e in events.events()]
        return read_trace(run_folder(run_id))

    @app.post("/api/runs", status_code=202)
    def start_run(body: StartRun) -> dict[str, str]:
        if api_key is None:
            raise HTTPException(
                503, f"Live runs are unavailable: set {API_KEY_VARIABLE}. Replays still work."
            )
        request = body.request.strip()
        if not request:
            raise HTTPException(422, "The Feature Request is empty")
        config = settings.engine
        if body.models and body.model_set is None:
            raise HTTPException(422, "Models can only be picked within a model set")
        if body.model_set is not None:
            models = settings.model_sets.get(body.model_set)
            if models is None:
                raise HTTPException(422, f"No model set '{body.model_set}' is configured")
            choices = settings.model_choices.get(body.model_set, {})
            for role, model in body.models.items():
                if model not in choices.get(role, ()):
                    raise HTTPException(
                        422, f"'{model}' is not a {role} model of the '{body.model_set}' set"
                    )
            config = config.with_models({**models, **body.models})
        try:
            llm = llm_factory(api_key)
        except Exception as error:
            log.exception("Could not create the model client")
            raise HTTPException(500, f"Could not create the model client: {error}") from error
        folder = new_run_folder(runs_dir, request, clock())
        events = LiveEventLog()
        with live_lock:
            if folder.name in live or folder.exists():
                raise HTTPException(409, "That run was just started; try again in a second")
            live[folder.name] = events

        def deliberate() -> None:
            try:
                run_deliberation(
                    request=request,
                    system_context=system_context,
                    prompts=prompts,
                    config=config,
                    llm=llm,
                    folder=folder,
                    extra_sinks=[events],
                )
            except Exception as error:
                # The service already ended the stream on run_failed; this
                # covers a failure before it started, so no stream hangs.
                if not events.finished:
                    log.exception("Run %s failed to start", folder.name)
                    events.emit(RunFailed(error=f"the run could not start: {error}"))

        threading.Thread(target=deliberate, name=folder.name, daemon=True).start()
        return {"run_id": folder.name}

    def grading_target(folder: Path) -> tuple[Expectation, FinishedRun]:
        """The run and its expectation, or _Ungradable with the reason. A
        sample run's committed grade is never replaced from the viewer."""
        run = read_finished_run(folder)
        if run is None:
            raise _Ungradable("This run has no Decision Document to grade.")
        expectation = find_expectation(run.document.request, expectations)
        if expectation is None:
            raise _Ungradable(
                "Only runs of the example Feature Requests can be graded: "
                "they are the ones with Hidden Ambiguities and a Target Question."
            )
        if is_sample(folder) and read_grade(folder) is not None:
            raise _Ungradable("This sample run keeps its committed grade.")
        return expectation, run

    @app.get("/api/runs/{run_id}/grade")
    def grade(run_id: str) -> dict[str, Any]:
        """The run's grade if it has one, whether it can be graded (and why
        not), whether grading is available, and the model that would grade."""
        folder = run_folder(run_id)
        try:
            grading_target(folder)
            reason = None
        except _Ungradable as refusal:
            reason = str(refusal)
        kept = read_grade(folder)
        return {
            "gradable": reason is None,
            "reason": reason,
            "available": api_key is not None,
            "grader_model": settings.engine.grader.model,
            "grade": kept.model_dump(mode="json") if kept is not None else None,
        }

    @app.post("/api/runs/{run_id}/grade")
    def grade_now(run_id: str) -> dict[str, Any]:
        """Grade the run with the Grader and keep the grade in its folder."""
        folder = run_folder(run_id)
        try:
            expectation, run = grading_target(folder)
        except _Ungradable as refusal:
            raise HTTPException(422, str(refusal)) from refusal
        if api_key is None:
            raise HTTPException(503, f"Grading is unavailable: set {API_KEY_VARIABLE}.")
        result = grade_run(
            expectation=expectation,
            run=run,
            prompts=prompts,
            config=settings.engine,
            llm=llm_factory(api_key),
        )
        graded = RunGrade(grader_model=settings.engine.grader.model, result=result)
        write_grade(folder, graded)
        return graded.model_dump(mode="json")

    @app.get("/api/runs/{run_id}/stream")
    def stream(run_id: str) -> StreamingResponse:
        """Server-sent events: every earlier event, then the live ones; the
        stream closes after decision_ready or run_failed. A viewer using
        EventSource must close it then, or the browser reconnects."""
        events = live_log(run_id)
        lines = _follow(events) if events is not None else _replay(run_folder(run_id))
        return StreamingResponse(
            lines, media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
        )

    # Mounted last, so every /api route above wins over a file of the same name.
    # Some Windows registries map .js to text/plain, and browsers refuse to
    # load an ES module served as anything but JavaScript.
    mimetypes.add_type("text/javascript", ".js")
    app.mount("/", _RevalidatedFiles(directory=VIEWER_DIR, html=True), name="viewer")
    return app


async def _follow(events: LiveEventLog) -> AsyncIterator[str]:
    async for event in events.follow():
        yield _sse(event.model_dump_json())


def _replay(folder: Path) -> Iterator[str]:
    """The trace's own lines, so a replay is byte for byte what a live
    subscriber saw. A trace the server stopped writing mid-run ends with a
    run_failed, so every stream ends on one of the two final events."""
    lines = trace_lines(folder)
    yield from (_sse(line) for line in lines)
    if not lines or json.loads(lines[-1])["type"] not in FINAL_EVENT_TYPES:
        interrupted = RunFailed(error="the run was interrupted before it ended")
        yield _sse(interrupted.model_dump_json())
