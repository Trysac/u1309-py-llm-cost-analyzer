"""Tests for py_llm_cost_analyzer.errors."""

from py_llm_cost_analyzer.errors import (
    CostAnalyzerError,
    LimitError,
    ParseError,
    PriceTableError,
    UnknownModelError,
    clip_input,
)


def test_base_error_code() -> None:
    error = CostAnalyzerError("boom")
    assert error.code == "cost_analyzer_error"
    assert str(error) == "boom"


def test_subclass_codes() -> None:
    assert ParseError("x").code == "parse_error"
    assert LimitError("x").code == "limit_exceeded"
    assert PriceTableError("x").code == "price_table_error"
    assert UnknownModelError("x").code == "unknown_model"
    assert isinstance(ParseError("x"), CostAnalyzerError)


def test_clip_input_short_value_is_untouched() -> None:
    assert clip_input("short") == "short"


def test_clip_input_long_value_is_clipped() -> None:
    clipped = clip_input("x" * 500)
    assert clipped.startswith("x")
    assert clipped.endswith("...")
    assert len(clipped) == 203
