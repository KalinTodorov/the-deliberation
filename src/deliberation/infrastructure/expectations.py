"""Reads the Eval's expectations from ``config/example-requests.md``, the one
source of truth (SPEC user story 11). Each section looks like::

    ## 3. Relationship health — `goes-cold.md`

    > The CRM should alert us when our relationship with a country goes cold.

    - "Cold" has no measurable definition.
    - Who is alerted?

    **Question:** should relationship health be measured by ...?

    **Owner:** Operations or the regional coordinator who owns the country

    **Pitfalls:**

    - Flags countries that are dormant by design as cold.

The Owner line and the Pitfalls are optional: bullets after ``**Pitfalls:**``
are Pitfalls, every bullet before it a Hidden Ambiguity. The request itself is
read from the named file in ``inputs/``, exactly as a run reads it, so a
graded run matches its expectation by its Feature Request.
A section that breaks the format fails loudly, naming the section.
"""

import re
from pathlib import Path

from deliberation.domain.evaluation import Expectation
from deliberation.infrastructure.errors import SetupError
from deliberation.infrastructure.inputs import read_request_file

HEADING = re.compile(r"^## \d+\.\s+(?P<title>.+?)\s+—\s+`(?P<file>[^`/\\]+\.md)`\s*$")
QUESTION = "**Question:**"
OWNER = "**Owner:**"
PITFALLS = "**Pitfalls:**"


def _section(heading: str, body: list[str], inputs_dir: Path) -> Expectation:
    match = HEADING.match(heading)
    if match is None:
        raise SetupError(f"Section '{heading}' names no request file (## N. Title — `file.md`)")
    path = inputs_dir / match["file"]
    if not path.is_file():
        raise SetupError(f"Section '{heading}': request file {path} not found")
    split = body.index(PITFALLS) if PITFALLS in body else len(body)
    ambiguities = [line[2:].strip() for line in body[:split] if line.startswith("- ")]
    pitfalls = [line[2:].strip() for line in body[split:] if line.startswith("- ")]
    questions = [line.removeprefix(QUESTION).strip() for line in body if line.startswith(QUESTION)]
    owners = [line.removeprefix(OWNER).strip() for line in body if line.startswith(OWNER)]
    if not ambiguities:
        raise SetupError(f"Section '{heading}' lists no Hidden Ambiguity ('- ' bullets)")
    if len(questions) != 1 or not questions[0]:
        raise SetupError(f"Section '{heading}' needs exactly one {QUESTION} line")
    if len(owners) > 1 or (owners and not owners[0]):
        raise SetupError(f"Section '{heading}' may have one non-empty {OWNER} line")
    if PITFALLS in body and not pitfalls:
        raise SetupError(f"Section '{heading}' has a {PITFALLS} line but no '- ' bullets under it")
    return Expectation(
        name=path.stem,
        title=match["title"],
        request=read_request_file(path),
        hidden_ambiguities=ambiguities,
        target_question=questions[0],
        owner=owners[0] if owners else None,
        pitfalls=pitfalls,
    )


def load_expectations(path: Path, inputs_dir: Path) -> list[Expectation]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SetupError(f"Expectations file {path} not found") from None
    sections: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if line.startswith("## "):
            sections.append((line.strip(), []))
        elif sections:
            sections[-1][1].append(line.strip())
    if not sections:
        raise SetupError(f"Expectations file {path} has no '## ' sections")
    return [_section(heading, body, inputs_dir) for heading, body in sections]
