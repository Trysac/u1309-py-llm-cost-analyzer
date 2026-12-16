"""Cost and savings estimation per endpoint.

Savings are estimated from prompt caching (repeated prefixes), batch
(latency-tolerant calls) and a cheaper model switch. All formulas are
documented in ``docs/ARCHITECTURE.md`` and exercised by a hand-calculated
fixture case in the tests.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from .models import EndpointReport, LogRecord, PriceEntry, PriceTable, Report

CHARS_PER_TOKEN = 4


def analyze(records: Sequence[LogRecord], prices: PriceTable) -> Report:
    """Compute cost, cost share and estimated savings per endpoint.

    Raises ``UnknownModelError`` when a record references a model that is not
    in the price table.
    """
    grouped: dict[str, list[LogRecord]] = {}
    for record in records:
        prices.get(record.model)
        grouped.setdefault(record.endpoint, []).append(record)

    entries = [
        _endpoint_report(endpoint, group, prices) for endpoint, group in sorted(grouped.items())
    ]
    total_cost = sum(entry.cost for entry in entries)
    entries = [
        replace(entry, share=entry.cost / total_cost if total_cost > 0 else 0.0)
        for entry in entries
    ]
    return Report(
        price_table_version=prices.version,
        endpoints=tuple(entries),
        total_cost=total_cost,
        total_caching_savings=sum(entry.caching_savings for entry in entries),
        total_batch_savings=sum(entry.batch_savings for entry in entries),
        total_switch_savings=sum(entry.switch_savings for entry in entries),
    )


def _endpoint_report(
    endpoint: str, records: Sequence[LogRecord], prices: PriceTable
) -> EndpointReport:
    cost = 0.0
    batch = 0.0
    for record in records:
        entry = prices.get(record.model)
        cost += _record_cost(record, entry)
        if record.batch_eligible:
            batch += _record_cost(record, entry) * entry.batch_discount
    switch_savings, switch_target = _switch_savings(records, prices)
    return EndpointReport(
        endpoint=endpoint,
        models=tuple(sorted({record.model for record in records})),
        requests=len(records),
        input_tokens=sum(record.input_tokens for record in records),
        cached_tokens=sum(record.cached_tokens for record in records),
        output_tokens=sum(record.output_tokens for record in records),
        cost=cost,
        share=0.0,
        caching_savings=_caching_savings(records, prices),
        batch_savings=batch,
        switch_savings=switch_savings,
        switch_target=switch_target,
    )


def _record_cost(record: LogRecord, entry: PriceEntry) -> float:
    return _tokens_cost(record.input_tokens, record.cached_tokens, record.output_tokens, entry)


def _tokens_cost(
    input_tokens: int, cached_tokens: int, output_tokens: int, entry: PriceEntry
) -> float:
    cached_price = entry.cached_input_per_million
    if cached_price is None:
        cached_price = entry.input_per_million
    return (
        input_tokens * entry.input_per_million
        + cached_tokens * cached_price
        + output_tokens * entry.output_per_million
    ) / 1_000_000


def _caching_savings(records: Sequence[LogRecord], prices: PriceTable) -> float:
    """Estimate savings from caching the repeated common prompt prefix."""
    grouped: dict[str, list[LogRecord]] = {}
    for record in records:
        grouped.setdefault(record.model, []).append(record)
    total = 0.0
    for model, group in sorted(grouped.items()):
        if len(group) < 2:
            continue
        prompts = [record.prompt for record in group]
        prefix_tokens = len(_common_prefix(prompts)) // CHARS_PER_TOKEN
        if prefix_tokens == 0:
            continue
        entry = prices.get(model)
        cached_price = entry.cached_input_per_million
        if cached_price is None or cached_price >= entry.input_per_million:
            continue
        repeats = len(group) - 1
        total += repeats * prefix_tokens * (entry.input_per_million - cached_price) / 1_000_000
    return total


def _switch_savings(records: Sequence[LogRecord], prices: PriceTable) -> tuple[float, str | None]:
    """Estimate savings from switching each model to the cheapest alternative."""
    grouped: dict[str, list[LogRecord]] = {}
    for record in records:
        grouped.setdefault(record.model, []).append(record)
    total = 0.0
    target: str | None = None
    best_saving = 0.0
    for model in sorted(grouped):
        group = grouped[model]
        entry = prices.get(model)
        cost = sum(_record_cost(record, entry) for record in group)
        input_tokens = sum(record.input_tokens for record in group)
        cached_tokens = sum(record.cached_tokens for record in group)
        output_tokens = sum(record.output_tokens for record in group)
        best_alternative: str | None = None
        best_cost = float("inf")
        for name in sorted(prices.entries):
            if name == model:
                continue
            alternative_cost = _tokens_cost(
                input_tokens, cached_tokens, output_tokens, prices.entries[name]
            )
            if alternative_cost < best_cost:
                best_cost = alternative_cost
                best_alternative = name
        if best_alternative is None:
            continue
        saving = cost - best_cost
        if saving <= 0.0:
            continue
        total += saving
        if saving > best_saving:
            best_saving = saving
            target = best_alternative
    return total, target


def _common_prefix(strings: Sequence[str]) -> str:
    """Return the longest common prefix of ``strings`` (must be non-empty)."""
    prefix = strings[0]
    for value in strings[1:]:
        limit = min(len(prefix), len(value))
        index = 0
        while index < limit and prefix[index] == value[index]:
            index += 1
        prefix = prefix[:index]
        if not prefix:
            break
    return prefix
