"""The expectations of the 9 example Feature Requests, read straight from
config/example-requests.md (SPEC user story 11): the real file is the test data."""

from pathlib import Path

import pytest

from deliberation.infrastructure.errors import SetupError
from deliberation.infrastructure.expectations import load_expectations
from deliberation.infrastructure.inputs import read_request_file

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "config" / "example-requests.md"
INPUTS = ROOT / "inputs"


def test_every_example_request_has_its_hidden_ambiguities_and_target_question():
    expectations = load_expectations(EXAMPLES, INPUTS)

    assert len(expectations) == 9
    assert sorted(e.name for e in expectations) == sorted(p.stem for p in INPUTS.glob("*.md"))
    for expectation in expectations:
        assert expectation.request == read_request_file(INPUTS / f"{expectation.name}.md")
        assert expectation.hidden_ambiguities
        assert expectation.target_question


def test_no_two_example_requests_share_a_feature_request():
    # A graded run is matched to its expectation by its Feature Request.
    requests = [e.request for e in load_expectations(EXAMPLES, INPUTS)]
    assert len(set(requests)) == len(requests)


def test_only_bullets_become_hidden_ambiguities():
    for expectation in load_expectations(EXAMPLES, INPUTS):
        for ambiguity in expectation.hidden_ambiguities:
            assert ambiguity and not ambiguity.startswith(("-", ">", "**")), expectation.name
            assert "**Question:**" not in ambiguity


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


def test_the_last_section_is_read_to_the_end_of_the_file():
    last = load_expectations(EXAMPLES, INPUTS)[-1]

    assert last.name == "less-data-entry"
    assert last.title == "Automated data entry"
    assert last.request == "The system should reduce the amount of manual data entry."
    assert last.hidden_ambiguities == [
        "Which tasks are automated? Extraction from emails, documents and meeting notes?",
        "How is extracted information verified, and who corrects it?",
        "Does automation introduce privacy or confidentiality risks?",
        "Is less effort worth more than accuracy?",
    ]
    assert last.target_question == (
        "automation and efficiency, or manual verification and accuracy?"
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
        (
            "## 2. Two questions — `goes-cold.md`\n\n- A gap.\n\n"
            "**Question:** this?\n\n**Question:** or that?\n",
            "needs exactly one",
        ),
        (
            "## 2. Empty question — `goes-cold.md`\n\n- A gap.\n\n**Question:**\n",
            "needs exactly one",
        ),
        (
            "## 2. Outside inputs — `../README.md`\n\n- A gap.\n\n**Question:** what?\n",
            "names no request file",
        ),
    ],
    ids=[
        "no-file",
        "missing-file",
        "no-gaps",
        "no-question",
        "two-questions",
        "empty-question",
        "path",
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


def test_a_file_with_no_sections_fails(tmp_path: Path):
    examples = tmp_path / "example-requests.md"
    examples.write_text("# Example requests\n\nNothing yet.\n", encoding="utf-8")

    with pytest.raises(SetupError, match="no '## ' sections"):
        load_expectations(examples, INPUTS)


def test_every_example_request_names_an_owner_and_two_pitfalls():
    for expectation in load_expectations(EXAMPLES, INPUTS):
        assert expectation.owner, expectation.name
        assert len(expectation.pitfalls) == 2, expectation.name


def test_bullets_under_pitfalls_are_pitfalls_not_hidden_ambiguities(tmp_path: Path):
    examples = tmp_path / "example-requests.md"
    examples.write_text(
        f"# Example requests\n\n{SECTION}\n**Owner:** Operations\n\n"
        "**Pitfalls:**\n\n- Flags dormant countries as cold.\n",
        encoding="utf-8",
    )

    (expectation,) = load_expectations(examples, INPUTS)

    assert expectation.hidden_ambiguities == ['"Cold" has no measurable definition.']
    assert expectation.pitfalls == ["Flags dormant countries as cold."]
    assert expectation.owner == "Operations"


@pytest.mark.parametrize(
    ("extra", "problem"),
    [
        ("**Pitfalls:**\n", "no '- ' bullets under it"),
        ("**Owner:** one\n\n**Owner:** two\n", "may have one non-empty"),
        ("**Owner:**\n", "may have one non-empty"),
    ],
    ids=["empty-pitfalls", "two-owners", "empty-owner"],
)
def test_a_broken_owner_or_pitfalls_section_fails_naming_it(
    tmp_path: Path, extra: str, problem: str
):
    examples = tmp_path / "example-requests.md"
    examples.write_text(f"# Example requests\n\n{SECTION}\n{extra}", encoding="utf-8")

    with pytest.raises(SetupError, match=problem):
        load_expectations(examples, INPUTS)
