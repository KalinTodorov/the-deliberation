"""Inputs: the Feature Request, the System Context and the agents' prompts.

The Feature Request is taken from the CLI argument, then a request file, then
the environment variable, in that order (SPEC user stories 2-5). A request file may open with a
Markdown heading naming it; the heading is not part of the request.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import get_args

from deliberation.application.evaluation import GRADER
from deliberation.domain.turns import Role
from deliberation.infrastructure.errors import SetupError

REQUEST_VARIABLE = "DELIBERATION_REQUEST"


def _read(path: Path, what: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SetupError(f"{what} {path} not found") from None


def read_request_file(path: Path) -> str:
    lines = _read(path, "Request file").strip().splitlines()
    if lines and lines[0].startswith("#"):
        lines = lines[1:]
    return "\n".join(lines).strip()


@dataclass(frozen=True)
class Preset:
    """A shipped example request (SPEC user story 7): a request file, named by
    its heading."""

    id: str
    title: str
    request: str


def load_presets(folder: Path) -> list[Preset]:
    presets = []
    for path in sorted(folder.glob("*.md")):
        first = path.read_text(encoding="utf-8").strip().splitlines()[:1]
        title = first[0].lstrip("#").strip() if first and first[0].startswith("#") else path.stem
        presets.append(Preset(id=path.stem, title=title, request=read_request_file(path)))
    return presets


def resolve_request(argument: str | None, file: Path | None, env: Mapping[str, str]) -> str:
    if argument and argument.strip():
        request = argument.strip()
    elif file is not None:
        request = read_request_file(file)
        if not request:
            raise SetupError(f"Request file {file} holds no Feature Request below its heading")
    else:
        request = env.get(REQUEST_VARIABLE, "").strip()
    if not request:
        raise SetupError(
            "No Feature Request given. Pass it as an argument "
            '(deliberation run "The CRM should ..."), as a file (--request-file '
            f"inputs/goes-cold.md), or in the {REQUEST_VARIABLE} environment variable."
        )
    return request


def read_system_context(path: Path) -> str:
    return _read(path, "System Context").strip()


# The Deliberation's three roles, then the Eval's Grader.
PROMPT_ROLES = (*get_args(Role), GRADER)


class FilePromptRepository:
    """One Markdown system prompt per role, read once from a folder, apart from
    the code (SPEC user story 57). A missing prompt fails at start-up, before
    any model is called."""

    def __init__(self, folder: Path) -> None:
        self._prompts = {
            role: _read(folder / f"{role}.md", "Prompt").strip() for role in PROMPT_ROLES
        }

    def get(self, role: str) -> str:
        return self._prompts[role]
