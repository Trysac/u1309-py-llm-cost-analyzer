"""Tests for py_llm_cost_analyzer.analysis."""

import json
from pathlib import Path

import pytest

from py_llm_cost_analyzer import (
    LogRecord,
    UnknownModelError,
    analyze,
    load_price_table,
    parse_jsonl,
    parse_price_table,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_hand_calculated_fixture_matches_report_totals_to_the_cent(
    hand_calc_report,
) -> None:
    """A hand-calculated fixture case matches the report totals to the cent."""
    assert round(hand_calc_report.total_cost, 2) == 3.36
    assert round(hand_calc_report.total_caching_savings, 2) == 0.03
    assert round(hand_calc_report.total_batch_savings, 2) == 0.30
    assert round(hand_calc_report.total_switch_savings, 2) == 3.21
    assert round(hand_calc_report.total_savings, 2) == 3.54


def test_hand_calculated_endpoint_details(hand_calc_report) -> None:
    chat, reports = hand_calc_report.endpoints
    assert chat.endpoint == "chat"
    assert chat.models == ("premium-model",)
    assert chat.cost == pytest.approx(0.60)
    assert chat.share == pytest.approx(0.6 / 3.36)
    assert chat.caching_savings == 0.0
    assert chat.batch_savings == pytest.approx(0.30)
    assert chat.switch_savings == pytest.approx(0.573)
    assert chat.switch_target == "cheap-model"
    assert reports.endpoint == "reports"
    assert reports.requests == 2
    assert reports.input_tokens == 400_000
    assert reports.cached_tokens == 200_000
    assert reports.output_tokens == 100_000
    assert reports.cost == pytest.approx(2.76)
    assert reports.share == pytest.approx(2.76 / 3.36)
    assert reports.caching_savings == pytest.approx(0.026325)
    assert reports.batch_savings == 0.0
    assert reports.switch_savings == pytest.approx(2.637)
    assert reports.switch_target == "cheap-model"


def test_empty_report(hand_calc_table) -> None:
    report = analyze([], hand_calc_table)
    assert report.endpoints == ()
    assert report.total_cost == 0.0
    assert report.total_savings == 0.0
    assert report.price_table_version == "handcalc-1"


def test_unknown_model_raises(hand_calc_table) -> None:
    record = LogRecord("mystery-model", "e", 1, 1, 0, "", False)
    with pytest.raises(UnknownModelError) as excinfo:
        analyze([record], hand_calc_table)
    assert excinfo.value.code == "unknown_model"


def test_zero_cost_gives_zero_share(hand_calc_table) -> None:
    record = LogRecord("premium-model", "free", 0, 0, 0, "", False)
    report = analyze([record], hand_calc_table)
    assert report.total_cost == 0.0
    assert report.endpoints[0].share == 0.0


def test_mixed_models_on_one_endpoint(hand_calc_table) -> None:
    records = [
        LogRecord("premium-model", "mixed", 1000, 100, 0, "shared prompt one", False),
        LogRecord("premium-model", "mixed", 1000, 100, 0, "shared prompt two", False),
        LogRecord("cheap-model", "mixed", 1000, 100, 0, "other", True),
    ]
    report = analyze(records, hand_calc_table)
    row = report.endpoints[0]
    assert row.models == ("cheap-model", "premium-model")
    # Only the repeated premium-model prompts count towards caching savings.
    prefix_tokens = len("shared prompt ") // 4
    assert row.caching_savings == pytest.approx(prefix_tokens * (3.0 - 0.3) / 1_000_000)
    assert row.switch_savings == pytest.approx(0.00858)
    assert row.switch_target == "cheap-model"
    assert row.batch_savings == pytest.approx(0.000105)


def test_switch_tie_breaks_lexicographically() -> None:
    table = parse_price_table(
        json.dumps(
            {
                "version": "t",
                "models": {
                    "a-alt": {
                        "input_per_million": 1.0,
                        "output_per_million": 1.0,
                        "effective_date": "2026-01-01",
                        "source": "s",
                    },
                    "b-alt": {
                        "input_per_million": 1.0,
                        "output_per_million": 1.0,
                        "effective_date": "2026-01-01",
                        "source": "s",
                    },
                    "main": {
                        "input_per_million": 2.0,
                        "output_per_million": 2.0,
                        "effective_date": "2026-01-01",
                        "source": "s",
                    },
                },
            }
        )
    )
    record = LogRecord("main", "e", 1000, 1000, 0, "", False)
    report = analyze([record], table)
    assert report.endpoints[0].switch_target == "a-alt"
    assert report.endpoints[0].switch_savings == pytest.approx(0.002)


def test_no_cheaper_model_means_no_switch_savings() -> None:
    table = parse_price_table(
        json.dumps(
            {
                "version": "t",
                "models": {
                    "only": {
                        "input_per_million": 1.0,
                        "output_per_million": 1.0,
                        "effective_date": "2026-01-01",
                        "source": "s",
                    },
                },
            }
        )
    )
    record = LogRecord("only", "e", 100, 100, 0, "", False)
    report = analyze([record], table)
    assert report.endpoints[0].switch_savings == 0.0
    assert report.endpoints[0].switch_target is None


def test_missing_cached_price_bills_cache_at_input_rate() -> None:
    table = parse_price_table(
        json.dumps(
            {
                "version": "t",
                "models": {
                    "m": {
                        "input_per_million": 2.0,
                        "output_per_million": 4.0,
                        "effective_date": "2026-01-01",
                        "source": "s",
                    },
                },
            }
        )
    )
    records = [
        LogRecord("m", "e", 0, 0, 500, "same prompt", False),
        LogRecord("m", "e", 0, 0, 500, "same prompt", False),
    ]
    report = analyze(records, table)
    row = report.endpoints[0]
    assert row.cost == pytest.approx(1000 * 2.0 / 1_000_000)
    assert row.caching_savings == 0.0


def test_cache_price_at_input_price_yields_no_caching_savings() -> None:
    table = parse_price_table(
        json.dumps(
            {
                "version": "t",
                "models": {
                    "m": {
                        "input_per_million": 2.0,
                        "output_per_million": 2.0,
                        "cached_input_per_million": 2.0,
                        "effective_date": "2026-01-01",
                        "source": "s",
                    },
                },
            }
        )
    )
    records = [
        LogRecord("m", "e", 10, 0, 0, "same prompt", False),
        LogRecord("m", "e", 10, 0, 0, "same prompt", False),
    ]
    report = analyze(records, table)
    assert report.endpoints[0].caching_savings == 0.0


def test_disjoint_prompts_have_no_caching_savings(hand_calc_table) -> None:
    records = [
        LogRecord("premium-model", "e", 100, 10, 0, "alpha", False),
        LogRecord("premium-model", "e", 100, 10, 0, "beta", False),
    ]
    report = analyze(records, hand_calc_table)
    assert report.endpoints[0].caching_savings == 0.0


def test_endpoints_are_sorted_by_name(hand_calc_table) -> None:
    records = [
        LogRecord("premium-model", "z-endpoint", 1, 1, 0, "", False),
        LogRecord("premium-model", "a-endpoint", 1, 1, 0, "", False),
    ]
    report = analyze(records, hand_calc_table)
    assert [entry.endpoint for entry in report.endpoints] == ["a-endpoint", "z-endpoint"]


def test_fixture_logs_report() -> None:
    """The stored fixture logs produce the expected per-endpoint numbers."""
    records = parse_jsonl((FIXTURES / "logs.txt").read_text(encoding="utf-8"))
    table = load_price_table(FIXTURES / "prices.json")
    report = analyze(records, table)
    by_endpoint = {entry.endpoint: entry for entry in report.endpoints}

    messages = by_endpoint["/v1/messages"]
    assert messages.cost == pytest.approx(0.01497)
    assert messages.caching_savings == pytest.approx(0.000027)
    assert messages.batch_savings == 0.0
    assert messages.switch_savings == pytest.approx(0.014526)
    assert messages.switch_target == "model-mini"

    chat = by_endpoint["/v1/chat/completions"]
    assert chat.input_tokens == 1500
    assert chat.cached_tokens == 500
    assert chat.cost == pytest.approx(0.008375)
    assert chat.batch_savings == pytest.approx(0.0041875)
    assert chat.switch_savings == pytest.approx(0.00806)

    generate = by_endpoint["/v1/generate"]
    assert generate.cost == pytest.approx(0.0009)
    assert generate.batch_savings == pytest.approx(0.000225)
    assert generate.switch_savings == 0.0
    assert generate.switch_target is None

    assert report.total_cost == pytest.approx(0.024245)
    assert report.total_savings == pytest.approx(0.0270255)
