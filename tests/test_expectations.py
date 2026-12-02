"""The expectations of the 21 example Feature Requests, read straight from
docs/example-requests.md (SPEC user story 11): the real file is the test data."""

from pathlib import Path

import pytest

from deliberation.infrastructure.errors import SetupError
from deliberation.infrastructure.expectations import load_expectations
from deliberation.infrastructure.inputs import read_request_file

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "docs" / "example-requests.md"
INPUTS = ROOT / "inputs"


def test_every_example_request_has_its_hidden_ambiguities_and_target_question():
    expectations = load_expectations(EXAMPLES, INPUTS)

    assert len(expectations) == 21
    assert sorted(e.name for e in expectations) == sorted(p.stem for p in INPUTS.glob("*.md"))
    for expectation in expectations:
        assert expectation.request == read_request_file(INPUTS / f"{expectation.name}.md")
        assert expectation.hidden_ambiguities
        assert expectation.target_question


def test_the_first_section_is_read_as_written():
    first = load_expectations(EXAMPLES, INPUTS)[0]

    assert first.name == "right-contact"
    assert first.title == "Contact identification"
    assert len(first.hidden_ambiguities) == 5
    assert first.hidden_ambiguities[1] == 'No definition of "better".'
    assert first.target_question == (
        "should contact prioritization rest on seniority, project relevance, "
        "recent engagement, or a combination?"
    )


SECTION = """\
## 1. Good — `goes-cold.md`

> The CRM should alert us when our relationship with a country goes cold.

- "Cold" has no measurable definition.

**Question:** what counts as cold?
"""


@pytest.mark.parametrize(
    ("broken", "problem"),
    [
        ("## 2. No file named\n\n- A gap.\n\n**Question:** what?\n", "names no request file"),
        ("## 2. Missing — `no-such-file.md`\n\n- A gap.\n\n**Question:** what?\n", "not found"),
        ("## 2. No gaps — `goes-cold.md`\n\n**Question:** what?\n", "no Hidden Ambiguity"),
        ("## 2. No question — `goes-cold.md`\n\n- A gap.\n", "needs exactly one"),
    ],
)
def test_a_section_that_breaks_the_format_fails_naming_it(
    tmp_path: Path, broken: str, problem: str
):
    examples = tmp_path / "example-requests.md"
    examples.write_text(f"# Example requests\n\nIntro.\n\n{SECTION}\n{broken}", encoding="utf-8")

    with pytest.raises(SetupError, match=problem) as error:
        load_expectations(examples, INPUTS)
    assert "## 2." in str(error.value)
