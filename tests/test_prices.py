"""Tests for py_llm_cost_analyzer.prices."""

import json
from pathlib import Path

import pytest

from py_llm_cost_analyzer import prices
from py_llm_cost_analyzer.errors import PriceTableError, UnknownModelError

FIXTURES = Path(__file__).parent / "fixtures"

VALID_ENTRY = {
    "input_per_million": 3.0,
    "output_per_million": 15.0,
    "cached_input_per_million": 0.3,
    "batch_discount": 0.5,
    "effective_date": "2026-01-01",
    "source": "synthetic fixture",
}

MISSING_INPUT = {"output_per_million": 1.0, "effective_date": "2026-01-01", "source": "s"}
MISSING_OUTPUT = {"input_per_million": 1.0, "effective_date": "2026-01-01", "source": "s"}
NO_DATE = {k: v for k, v in VALID_ENTRY.items() if k != "effective_date"}
NO_SOURCE = {k: v for k, v in VALID_ENTRY.items() if k != "source"}


def _table_text(models: object) -> str:
    return json.dumps({"version": "v1", "models": models})


def _models_text(entry: object) -> str:
    return _table_text({"m": entry})


def test_load_fixture_price_table() -> None:
    """The price table is a versioned file with date and source per model."""
    table = prices.load_price_table(FIXTURES / "prices.json")
    assert table.version == "2026.12.0-test"
    entry = table.get("model-sonnet")
    assert entry.input_per_million == 3.0
    assert entry.output_per_million == 15.0
    assert entry.cached_input_per_million == 0.3
    assert entry.batch_discount == 0.5
    assert entry.effective_date == "2026-01-01"
    assert entry.source == "synthetic test fixture"


def test_default_price_table_is_bundled() -> None:
    table = prices.default_price_table()
    assert table.version == "2026.12.0"
    assert "model-sonnet" in table.entries
    assert "synthetic" in table.get("model-mini").source


def test_optional_fields_default() -> None:
    minimal = {
        "input_per_million": 1.0,
        "output_per_million": 2.0,
        "effective_date": "2026-02-02",
        "source": "s",
    }
    entry = prices.parse_price_table(_models_text(minimal)).get("m")
    assert entry.cached_input_per_million is None
    assert entry.batch_discount == 0.0


def test_entries_are_immutable() -> None:
    table = prices.parse_price_table(_models_text(VALID_ENTRY))
    with pytest.raises(TypeError):
        table.entries["other"] = table.entries["m"]


def test_unknown_model() -> None:
    table = prices.parse_price_table(_models_text(VALID_ENTRY))
    with pytest.raises(UnknownModelError) as excinfo:
        table.get("nope")
    assert excinfo.value.code == "unknown_model"


def test_missing_price_table_file() -> None:
    with pytest.raises(PriceTableError, match="cannot read"):
        prices.load_price_table("/nonexistent/prices.json")


def test_model_count_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prices, "MAX_PRICE_MODELS", 1)
    with pytest.raises(PriceTableError, match="models"):
        prices.parse_price_table(_table_text({"a": VALID_ENTRY, "b": VALID_ENTRY}))


def test_table_size_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prices, "MAX_PRICE_TABLE_CHARS", 10)
    with pytest.raises(PriceTableError, match="characters"):
        prices.parse_price_table(_models_text(VALID_ENTRY))


@pytest.mark.parametrize(
    ("text", "match"),
    [
        ("{", "not valid JSON"),
        ("[]", "object"),
        (json.dumps({"models": {}}), "version"),
        (json.dumps({"version": 1, "models": {}}), "version"),
        (json.dumps({"version": "v"}), "models"),
        (json.dumps({"version": "v", "models": []}), "models"),
        (_models_text(5), "object"),
        (_models_text(MISSING_INPUT), "input_per_million"),
        (_models_text(MISSING_OUTPUT), "output_per_million"),
        (_models_text({**VALID_ENTRY, "input_per_million": -1.0}), "negative"),
        (_models_text({**VALID_ENTRY, "input_per_million": True}), "number"),
        (_models_text({**VALID_ENTRY, "input_per_million": "3"}), "number"),
        (_models_text({**VALID_ENTRY, "cached_input_per_million": -1.0}), "negative"),
        (_models_text({**VALID_ENTRY, "batch_discount": True}), "batch_discount"),
        (_models_text({**VALID_ENTRY, "batch_discount": -0.1}), "batch_discount"),
        (_models_text({**VALID_ENTRY, "batch_discount": 1.5}), "batch_discount"),
        (_models_text({**VALID_ENTRY, "batch_discount": "half"}), "batch_discount"),
        (_models_text({**VALID_ENTRY, "effective_date": "2026-13-01"}), "ISO date"),
        (_models_text({**VALID_ENTRY, "effective_date": "yesterday"}), "ISO date"),
        (_models_text(NO_DATE), "effective_date"),
        (_models_text(NO_SOURCE), "source"),
        (_models_text({**VALID_ENTRY, "source": ""}), "source"),
        (_table_text({"": VALID_ENTRY}), "model names"),
    ],
)
def test_invalid_price_tables(text: str, match: str) -> None:
    with pytest.raises(PriceTableError, match=match):
        prices.parse_price_table(text)
