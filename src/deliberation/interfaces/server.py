"""The HTTP demo server (SPEC, HTTP demo server): the API the viewer builds on.

A run started here happens in a background thread and writes the same run
folder as the CLI. Its live stream follows the run's event log; any other run
is streamed from its trace file, so live and replay are the same data.

The LLM client is made by an injected factory, so tests run the server with
the scripted fake LLM and never need an API key or the network.
"""

import json
import logging
import threading
from collections.abc import Callable, Iterator
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from deliberation.application.ports import LlmClient
from deliberation.domain.events import RunFailed
from deliberation.infrastructure.inputs import (
    FilePromptRepository,
    load_presets,
    read_system_context,
)
from deliberation.infrastructure.live_log import LiveEventLog
from deliberation.infrastructure.run_folder import (
    find_run,
    is_run_id,
    list_runs,
    new_run_folder,
    read_trace,
)
from deliberation.infrastructure.settings import API_KEY_VARIABLE, Settings
from deliberation.interfaces.composition import run_deliberation

log = logging.getLogger(__name__)


class StartRun(BaseModel):
    request: str = Field(min_length=1, max_length=4000)


def _sse(event_json: str) -> str:
    return f"data: {event_json}\n\n"


def create_app(
    *,
    settings: Settings,
    api_key: str | None,
    runs_dir: Path,
    presets_dir: Path,
    llm_factory: Callable[[str], LlmClient],
    clock: Callable[[], datetime] = datetime.now,
) -> FastAPI:
    """Prompts and the System Context are read now, so a setup problem stops
    the server at start-up rather than failing the first run."""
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

    @app.get("/api/status")
    def status() -> dict[str, object]:
        return {"live_available": api_key is not None, "models": settings.engine.models()}

    @app.get("/api/presets")
    def presets() -> list[dict[str, str]]:
        return [asdict(p) for p in load_presets(presets_dir)]

    @app.get("/api/runs")
    def runs() -> list[dict[str, Any]]:
        return [asdict(r) for r in list_runs(runs_dir)]

    @app.get("/api/runs/{run_id}/trace")
    def trace(run_id: str) -> list[dict[str, Any]]:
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
                    config=settings.engine,
                    llm=llm_factory(api_key),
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

    @app.get("/api/runs/{run_id}/stream")
    def stream(run_id: str) -> StreamingResponse:
        """Server-sent events: every earlier event, then the live ones; the
        stream closes after decision_ready or run_failed. A viewer using
        EventSource must close it then, or the browser reconnects."""
        lines: Iterator[str]
        with live_lock:
            events = live.get(run_id)
        if events is not None:
            lines = (_sse(e.model_dump_json()) for e in events.follow())
        else:
            lines = (_sse(json.dumps(e)) for e in read_trace(run_folder(run_id)))
        return StreamingResponse(
            lines, media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
        )

    return app
