"""The command line: ``deliberation run`` starts one real Deliberation.

    uv run deliberation run "The CRM should alert us when ..."
    uv run deliberation run --request-file inputs/goes-cold.md --round-ceiling 4
    uv run deliberation run --set critic.model=openai/gpt-4.1 --set critic.temperature=0.3

Setup problems (no API key, no request, a bad setting) are reported before
any model is called, with exit code 2. A run that aborts exits with 1.
"""

import argparse
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from deliberation.application.ports import LlmError
from deliberation.application.service import DeliberationError
from deliberation.infrastructure.inputs import (
    FilePromptRepository,
    read_system_context,
    resolve_request,
)
from deliberation.infrastructure.openrouter import OpenRouterClient
from deliberation.infrastructure.settings import (
    SetupError,
    load_environment,
    load_settings,
    require_api_key,
)
from deliberation.interfaces.composition import new_run_folder, run_deliberation


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="deliberation", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run one Deliberation through OpenRouter")
    run.add_argument("request", nargs="?", help="the Feature Request (highest precedence)")
    run.add_argument(
        "--request-file", type=Path, help="a file holding the Feature Request; a heading is ignored"
    )
    run.add_argument(
        "--config", type=Path, default=Path("config/engine.yaml"), help="the configuration file"
    )
    run.add_argument("--round-ceiling", type=int, help="override termination.round_ceiling")
    run.add_argument(
        "--set",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="override any setting, e.g. critic.model=openai/gpt-4.1 (repeatable)",
    )
    run.add_argument("--runs-dir", type=Path, default=Path("runs"), help="where run folders go")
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

    folder = new_run_folder(args.runs_dir, request, datetime.now())
    try:
        run_deliberation(
            request=request,
            system_context=system_context,
            prompts=prompts,
            config=settings.engine_config(),
            llm=OpenRouterClient(api_key),
            folder=folder,
        )
    except (DeliberationError, LlmError) as error:
        print(f"error: {error}\nTrace: {folder}", file=sys.stderr)
        return 1
    print(f"\nRun folder: {folder}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    return _run(args)


if __name__ == "__main__":
    sys.exit(main())
