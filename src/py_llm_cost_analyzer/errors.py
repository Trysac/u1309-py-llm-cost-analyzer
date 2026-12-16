"""Typed error hierarchy with stable machine-readable codes.

Every error raised by the library derives from :class:`CostAnalyzerError`
and carries a ``code`` attribute so callers can branch on failure modes
without parsing messages. Messages never contain more than 200 characters of
the offending input.
"""

from __future__ import annotations

MAX_MESSAGE_INPUT_CHARS = 200


def clip_input(value: str, limit: int = MAX_MESSAGE_INPUT_CHARS) -> str:
    """Return ``value`` clipped so error messages never leak large inputs."""
    if len(value) <= limit:
        return value
    return value[:limit] + "..."


class CostAnalyzerError(Exception):
    """Base class for all errors raised by the library.

    Attributes:
        code: Stable machine-readable failure code.
    """

    code = "cost_analyzer_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ParseError(CostAnalyzerError):
    """A log line could not be parsed."""

    code = "parse_error"


class LimitError(CostAnalyzerError):
    """Input exceeded a named size or depth limit."""

    code = "limit_exceeded"


class PriceTableError(CostAnalyzerError):
    """The price table is missing fields or holds invalid values."""

    code = "price_table_error"


class UnknownModelError(CostAnalyzerError):
    """A log record references a model absent from the price table."""

    code = "unknown_model"
