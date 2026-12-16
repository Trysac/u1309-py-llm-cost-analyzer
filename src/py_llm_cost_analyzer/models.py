"""Core data model: log records, price entries and reports."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .errors import UnknownModelError


@dataclass(frozen=True)
class LogRecord:
    """One normalized, provider-independent request log entry.

    ``input_tokens`` counts only uncached input tokens; ``cached_tokens``
    counts tokens served from a prompt cache. ``batch_eligible`` marks
    latency-tolerant calls that could run in a batch.
    """

    model: str
    endpoint: str
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    prompt: str
    batch_eligible: bool


@dataclass(frozen=True)
class PriceEntry:
    """Per-million-token prices for one model, with provenance.

    ``cached_input_per_million`` is ``None`` when no cached-input price is
    known; cached tokens are then billed at the input price.
    """

    model: str
    input_per_million: float
    output_per_million: float
    cached_input_per_million: float | None
    batch_discount: float
    effective_date: str
    source: str


@dataclass(frozen=True)
class PriceTable:
    """A versioned, immutable collection of price entries."""

    version: str
    entries: Mapping[str, PriceEntry]

    def get(self, model: str) -> PriceEntry:
        """Return the entry for ``model`` or raise ``UnknownModelError``."""
        try:
            return self.entries[model]
        except KeyError:
            raise UnknownModelError(
                f"model {model!r} is not in price table {self.version!r}"
            ) from None


@dataclass(frozen=True)
class EndpointReport:
    """Cost and estimated savings for one endpoint."""

    endpoint: str
    models: tuple[str, ...]
    requests: int
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    cost: float
    share: float
    caching_savings: float
    batch_savings: float
    switch_savings: float
    switch_target: str | None


@dataclass(frozen=True)
class Report:
    """Aggregated report across all endpoints."""

    price_table_version: str
    endpoints: tuple[EndpointReport, ...]
    total_cost: float
    total_caching_savings: float
    total_batch_savings: float
    total_switch_savings: float

    @property
    def total_savings(self) -> float:
        """Sum of all estimated savings."""
        return self.total_caching_savings + self.total_batch_savings + self.total_switch_savings
