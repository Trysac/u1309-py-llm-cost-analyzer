"""Shared fixtures: the hand-calculated fixture case used by several tests.

Hand calculation (prices per million tokens):

- premium-model: input 3.0, output 15.0, cached 0.3, batch discount 0.5
- cheap-model:  input 0.15, output 0.6, cached 0.015, batch discount 0.5

Endpoint "reports" (2 requests, premium-model, 200k in / 100k cached / 50k out
each, shared 39000-character prefix = 9750 tokens):

- cost = 2 * (200000*3.0 + 100000*0.3 + 50000*15.0) / 1e6 = 2.76
- caching savings = 1 * 9750 * (3.0 - 0.3) / 1e6 = 0.026325
- switch to cheap-model = 2.76 - 0.123 = 2.637

Endpoint "chat" (1 request, premium-model, 100k in / 0 cached / 20k out,
latency-tolerant):

- cost = (100000*3.0 + 20000*15.0) / 1e6 = 0.60
- batch savings = 0.60 * 0.5 = 0.30
- switch to cheap-model = 0.60 - 0.027 = 0.573

Totals to the cent: cost 3.36, caching 0.03, batch 0.30, switch 3.21,
total savings 3.54.
"""

from __future__ import annotations

import json

import pytest

from py_llm_cost_analyzer import LogRecord, analyze, parse_price_table
from py_llm_cost_analyzer.models import PriceTable, Report

HAND_CALC_MODELS = {
    "premium-model": {
        "input_per_million": 3.0,
        "output_per_million": 15.0,
        "cached_input_per_million": 0.3,
        "batch_discount": 0.5,
        "effective_date": "2026-01-01",
        "source": "hand-calculated fixture prices",
    },
    "cheap-model": {
        "input_per_million": 0.15,
        "output_per_million": 0.6,
        "cached_input_per_million": 0.015,
        "batch_discount": 0.5,
        "effective_date": "2026-01-01",
        "source": "hand-calculated fixture prices",
    },
}

PREFIX = ("You are a corporate reporting assistant. " * 1000)[:39_000]


@pytest.fixture
def hand_calc_table() -> PriceTable:
    return parse_price_table(json.dumps({"version": "handcalc-1", "models": HAND_CALC_MODELS}))


@pytest.fixture
def hand_calc_records() -> list[LogRecord]:
    return [
        LogRecord(
            model="premium-model",
            endpoint="reports",
            input_tokens=200_000,
            output_tokens=50_000,
            cached_tokens=100_000,
            prompt=PREFIX + "Q1 summary.",
            batch_eligible=False,
        ),
        LogRecord(
            model="premium-model",
            endpoint="reports",
            input_tokens=200_000,
            output_tokens=50_000,
            cached_tokens=100_000,
            prompt=PREFIX + "Q2 summary.",
            batch_eligible=False,
        ),
        LogRecord(
            model="premium-model",
            endpoint="chat",
            input_tokens=100_000,
            output_tokens=20_000,
            cached_tokens=0,
            prompt="hello",
            batch_eligible=True,
        ),
    ]


@pytest.fixture
def hand_calc_report(hand_calc_table: PriceTable, hand_calc_records: list[LogRecord]) -> Report:
    return analyze(hand_calc_records, hand_calc_table)
