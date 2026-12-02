"""The error every input and settings loader raises for a problem the
engineer must fix before a Deliberation can start."""


class SetupError(Exception):
    """Something the engineer must fix before a Deliberation can start. The
    message says what and how (SPEC user story 10)."""
