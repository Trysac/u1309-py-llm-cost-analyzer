"""Tests for py_llm_cost_analyzer.report (Markdown and JSON output)."""

import json

from py_llm_cost_analyzer import analyze, to_json, to_markdown


def test_markdown_output(hand_calc_report) -> None:
    markdown = to_markdown(hand_calc_report)
    assert "# LLM cost report" in markdown
    assert "Price table version: handcalc-1" in markdown
    assert "| reports | premium-model | 2 |" in markdown
    assert "| 2.76 | 82.1% |" in markdown
    assert "**3.36**" in markdown
    assert "**100.0%**" in markdown
    assert "cheap-model" in markdown
    assert "Estimated total savings: $3.54" in markdown


def test_json_output(hand_calc_report) -> None:
    payload = json.loads(to_json(hand_calc_report))
    assert payload["price_table_version"] == "handcalc-1"
    assert payload["totals"]["cost"] == 3.36
    assert payload["totals"]["total_savings"] == 3.54
    chat = payload["endpoints"][0]
    assert chat["endpoint"] == "chat"
    assert chat["cost"] == 0.6
    assert chat["switch_target"] == "cheap-model"


def test_markdown_empty_report(hand_calc_table) -> None:
    markdown = to_markdown(analyze([], hand_calc_table))
    assert "**0.00**" in markdown
    assert "Estimated total savings: $0.00" in markdown


def test_json_empty_report(hand_calc_table) -> None:
    payload = json.loads(to_json(analyze([], hand_calc_table)))
    assert payload["endpoints"] == []
    assert payload["totals"]["cost"] == 0.0
    assert payload["totals"]["total_savings"] == 0.0
