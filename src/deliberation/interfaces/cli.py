"""The command line: ``deliberation run`` starts one real Deliberation
through OpenRouter (SPEC user stories 1-11); ``deliberation serve`` starts
the demo server; ``deliberation eval`` deliberates the example requests anew
and grades each against its Hidden Ambiguities and Target Question, or with
``--grade`` re-grades finished runs with no new debate.

    uv run deliberation run "The CRM should alert us when ..."
    uv run deliberation run --request-file inputs/goes-cold.md --round-ceiling 4
    uv run deliberation run --set critic.model=openai/gpt-4.1 --set critic.temperature=0.3
    uv run deliberation serve --port 8000
    uv run deliberation eval --only goes-cold right-contact --model-set paid --jobs 2
    uv run deliberation eval --grade 20261203-201141-the-crm-should-alert-us

Setup problems (no API key, no request, a bad setting, an unknown run,
request name or model set) are reported before any model is called, with
exit code 2. A Deliberation that aborts exits with 1 from ``run``; in an Eval
it is reported as failed and the others go on.
"""

import argparse
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from deliberation.application.evaluation import FinishedRun
from deliberation.application.service import DeliberationError
from deliberation.domain.evaluation import Expectation, RequestResult, find_expectation
from deliberation.infrastructure.errors import SetupError
from deliberation.infrastructure.eval_report import headline_text, result_line
from deliberation.infrastructure.expectations import load_expectations
from deliberation.infrastructure.inputs import (
    FilePromptRepository,
    read_system_context,
    resolve_request,
)
from deliberation.infrastructure.openrouter import OpenRouterClient
from deliberation.infrastructure.run_folder import find_run, new_run_folder, read_finished_run
from deliberation.infrastructure.settings import (
    API_KEY_VARIABLE,
    load_environment,
    load_settings,
    optional_api_key,
    require_api_key,
)
from deliberation.interfaces.composition import grade_runs, run_and_grade, run_deliberation

RUNS_DIR = Path("runs")
PRESETS_DIR = Path("inputs")
EVALS_DIR = Path("evals")
EXAMPLE_REQUESTS = Path("config/example-requests.md")


def _add_settings_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--config", type=Path, default=Path("config/engine.yaml"), help="the configuration file"
    )
    parser.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="override any setting, e.g. critic.model=openai/gpt-4.1 (repeatable)",
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="deliberation", description="The Deliberation Engine.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run one Deliberation through OpenRouter")
    run.add_argument("request", nargs="?", help="the Feature Request (highest precedence)")
    run.add_argument(
        "--request-file", type=Path, help="a file holding the Feature Request; a heading is ignored"
    )
    run.add_argument("--round-ceiling", type=int, help="override termination.round_ceiling")
    _add_settings_arguments(run)
    serve = commands.add_parser("serve", help="serve the demo API on this machine")
    serve.add_argument("--host", default="127.0.0.1", help="the address to listen on")
    serve.add_argument("--port", type=int, default=8000, help="the port to listen on")
    _add_settings_arguments(serve)
    evaluate = commands.add_parser(
        "eval", help="deliberate the example requests and grade each against its expectations"
    )
    evaluate.add_argument(
        "--only",
        nargs="+",
        metavar="NAME",
        help="run only these example requests, by input file name (e.g. goes-cold)",
    )
    evaluate.add_argument(
        "--model-set", help="debate on this configured model set instead of the configured models"
    )
    evaluate.add_argument(
        "--jobs", type=int, default=4, help="how many Deliberations at once (default 4)"
    )
    evaluate.add_argument(
        "--grade",
        nargs="+",
        metavar="RUN_ID",
        help="re-grade these existing runs (sample or local) instead; no new debate",
    )
    _add_settings_arguments(evaluate)
    return parser


def _run(args: argparse.Namespace) -> int:
    overrides = list(args.set)
    if args.round_ceiling is not None:
        overrides.append(f"termination.round_ceiling={args.round_ceiling}")
    try:
        env = load_environment()
        settings = load_settings(args.config, overrides)
        request = resolve_request(args.request, args.request_file, env)
        api_key = require_api_key(env)
        prompts = FilePromptRepository(settings.prompts)
        system_context = read_system_context(settings.system_context)
    except SetupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    folder = new_run_folder(RUNS_DIR, request, datetime.now())
    try:
        run_deliberation(
            request=request,
            system_context=system_context,
            prompts=prompts,
            config=settings.engine,
            llm=OpenRouterClient(api_key),
            folder=folder,
        )
    except DeliberationError as error:
        print(f"error: {error}\nTrace: {folder}", file=sys.stderr)
        return 1
    print(f"\nRun folder: {folder}")
    return 0


def _serve(args: argparse.Namespace) -> int:
    """Without an API key the server still starts: replays work, live runs
    and grading are reported unavailable."""
    try:
        import uvicorn

        from deliberation.interfaces.server import create_app
    except ImportError:
        print("error: the demo server needs its extra: uv sync --extra demo", file=sys.stderr)
        return 2
    try:
        env = load_environment()
        settings = load_settings(args.config, args.set)
        api_key = optional_api_key(env)
        app = create_app(
            settings=settings,
            api_key=api_key,
            runs_dir=RUNS_DIR,
            presets_dir=PRESETS_DIR,
            llm_factory=OpenRouterClient,
            expectations=load_expectations(EXAMPLE_REQUESTS, PRESETS_DIR),
        )
    except SetupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if api_key is None:
        print(
            f"Live runs and grading unavailable: {API_KEY_VARIABLE} is not set. Replays still work."
        )
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def _runs_to_grade(
    run_ids: Sequence[str], expectations: Sequence[Expectation]
) -> list[tuple[Expectation, FinishedRun]]:
    """Each run with the expectation of the Feature Request it deliberated."""
    matched = []
    for run_id in run_ids:
        folder = find_run(RUNS_DIR, run_id)
        if folder is None:
            raise SetupError(f"No run '{run_id}' in {RUNS_DIR} or {RUNS_DIR / 'samples'}")
        run = read_finished_run(folder)
        if run is None:
            raise SetupError(f"Run '{run_id}' has no Decision Document to grade")
        expectation = find_expectation(run.document.request, expectations)
        if expectation is None:
            raise SetupError(
                f"Run '{run_id}' deliberated a request that is not one of the example "
                f"Feature Requests in {EXAMPLE_REQUESTS}"
            )
        matched.append((expectation, run))
    return matched


def _selected(
    names: Sequence[str] | None, expectations: Sequence[Expectation]
) -> list[Expectation]:
    """The named example requests, in the order of the examples; all of them
    when none are named."""
    if not names:
        return list(expectations)
    known = {e.name for e in expectations}
    unknown = [name for name in names if name not in known]
    if unknown:
        raise SetupError(
            f"No example request '{unknown[0]}' in {EXAMPLE_REQUESTS}; "
            f"the names are the request files in {PRESETS_DIR}, e.g. goes-cold"
        )
    return [e for e in expectations if e.name in names]


def _eval(args: argparse.Namespace) -> int:
    if args.grade and (args.only or args.model_set):
        print(
            "error: --grade re-grades existing runs on the models they ran on; "
            "--only and --model-set choose fresh runs",
            file=sys.stderr,
        )
        return 2
    if args.jobs < 1:
        print("error: --jobs must be at least 1", file=sys.stderr)
        return 2
    return _grade(args) if args.grade else _run_and_grade(args)


def _grade(args: argparse.Namespace) -> int:
    try:
        env = load_environment()
        settings = load_settings(args.config, args.set)
        expectations = load_expectations(EXAMPLE_REQUESTS, PRESETS_DIR)
        runs = _runs_to_grade(args.grade, expectations)
        api_key = require_api_key(env)
        prompts = FilePromptRepository(settings.prompts)
    except SetupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    folder, report = grade_runs(
        runs=runs,
        prompts=prompts,
        config=settings.engine,
        llm=OpenRouterClient(api_key),
        evals_dir=EVALS_DIR,
        now=datetime.now(),
    )
    for result in report.results:
        print(result_line(result))
    print(f"\n{headline_text(report.headline)}\nReport: {folder}")
    return 0


def _run_and_grade(args: argparse.Namespace) -> int:
    try:
        env = load_environment()
        settings = load_settings(args.config, args.set, model_set=args.model_set)
        expectations = _selected(args.only, load_expectations(EXAMPLE_REQUESTS, PRESETS_DIR))
        api_key = require_api_key(env)
        prompts = FilePromptRepository(settings.prompts)
        system_context = read_system_context(settings.system_context)
    except SetupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    models = ", ".join(f"{role}={model}" for role, model in settings.engine.models().items())
    print(
        f"Eval of {len(expectations)} example requests, {args.jobs} at a time\n"
        f"  Models: {models}\n  Grader: {settings.engine.grader.model}"
    )
    finished = 0

    def progress(result: RequestResult) -> None:
        nonlocal finished
        finished += 1
        print(f"[{finished}/{len(expectations)}] {result_line(result)}", flush=True)

    folder, report = run_and_grade(
        expectations=expectations,
        system_context=system_context,
        prompts=prompts,
        config=settings.engine,
        llm=OpenRouterClient(api_key),
        runs_dir=RUNS_DIR,
        evals_dir=EVALS_DIR,
        jobs=args.jobs,
        clock=datetime.now,
        progress=progress,
    )
    print(f"\n{headline_text(report.headline)}\nReport: {folder}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    commands = {"run": _run, "serve": _serve, "eval": _eval}
    return commands[args.command](args)
