"""Loading and validation of versioned price tables.

A price table is a JSON object with a string ``version`` and a ``models``
object; every model needs input and output prices per million tokens, an ISO
``effective_date`` and a ``source``. Optional fields are
``cached_input_per_million`` (``None`` means cached tokens are billed at the
input price) and ``batch_discount`` (fraction in ``[0, 1]``, default ``0``).
"""

from __future__ import annotations

import json
from datetime import date
from importlib import resources
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .errors import PriceTableError, clip_input
from .models import PriceEntry, PriceTable

MAX_PRICE_MODELS = 1024
MAX_PRICE_TABLE_CHARS = 1_048_576
DEFAULT_PRICE_TABLE_RESOURCE = "prices.json"


def parse_price_table(text: str) -> PriceTable:
    """Parse and validate price table JSON text into an immutable table."""
    if len(text) > MAX_PRICE_TABLE_CHARS:
        raise PriceTableError(f"price table exceeds {MAX_PRICE_TABLE_CHARS} characters")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PriceTableError(f"price table is not valid JSON: {clip_input(text)}") from exc
    if not isinstance(payload, dict):
        raise PriceTableError("price table must be a JSON object")
    version = payload.get("version")
    if not isinstance(version, str) or not version:
        raise PriceTableError("price table requires a non-empty string field 'version'")
    models = payload.get("models")
    if not isinstance(models, dict):
        raise PriceTableError("price table requires a 'models' object")
    if len(models) > MAX_PRICE_MODELS:
        raise PriceTableError(f"price table exceeds {MAX_PRICE_MODELS} models")
    entries: dict[str, PriceEntry] = {}
    for name, raw in models.items():
        if not isinstance(name, str) or not name:
            raise PriceTableError("model names must be non-empty strings")
        entries[name] = _parse_entry(name, raw)
    return PriceTable(version=version, entries=MappingProxyType(entries))


def load_price_table(path: Path | str) -> PriceTable:
    """Load and validate a price table from a JSON file."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise PriceTableError(f"cannot read price table: {exc}") from exc
    return parse_price_table(text)


def default_price_table() -> PriceTable:
    """Return the price table bundled with the package.

    The bundled table carries clearly marked synthetic example prices; it is
    not real provider pricing.
    """
    resource = resources.files("py_llm_cost_analyzer").joinpath(DEFAULT_PRICE_TABLE_RESOURCE)
    return parse_price_table(resource.read_text(encoding="utf-8"))


def _parse_entry(name: str, raw: Any) -> PriceEntry:
    if not isinstance(raw, dict):
        raise PriceTableError(f"price entry for model {name!r} must be a JSON object")
    input_price = _required_price(raw, "input_per_million", name)
    output_price = _required_price(raw, "output_per_million", name)
    cached_price: float | None = None
    if raw.get("cached_input_per_million") is not None:
        cached_price = _price_value(
            raw["cached_input_per_million"], "cached_input_per_million", name
        )
    batch_raw = raw.get("batch_discount", 0.0)
    if isinstance(batch_raw, bool) or not isinstance(batch_raw, (int, float)):
        raise PriceTableError(f"batch_discount for model {name!r} must be a number in [0, 1]")
    batch_discount = float(batch_raw)
    if not 0.0 <= batch_discount <= 1.0:
        raise PriceTableError(f"batch_discount for model {name!r} must be a number in [0, 1]")
    effective_date = raw.get("effective_date")
    if not isinstance(effective_date, str):
        raise PriceTableError(f"effective_date for model {name!r} must be an ISO date (YYYY-MM-DD)")
    try:
        date.fromisoformat(effective_date)
    except ValueError as exc:
        raise PriceTableError(f"effective_date for model {name!r} is not a valid ISO date") from exc
    source = raw.get("source")
    if not isinstance(source, str) or not source:
        raise PriceTableError(f"source for model {name!r} must be a non-empty string")
    return PriceEntry(
        model=name,
        input_per_million=input_price,
        output_per_million=output_price,
        cached_input_per_million=cached_price,
        batch_discount=batch_discount,
        effective_date=effective_date,
        source=source,
    )


def _required_price(raw: dict[str, Any], field: str, model: str) -> float:
    if field not in raw:
        raise PriceTableError(f"model {model!r} is missing required field {field!r}")
    return _price_value(raw[field], field, model)


def _price_value(raw: Any, field: str, model: str) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise PriceTableError(f"{field} for model {model!r} must be a non-negative number")
    value = float(raw)
    if value < 0:
        raise PriceTableError(f"{field} for model {model!r} must not be negative")
    return value
