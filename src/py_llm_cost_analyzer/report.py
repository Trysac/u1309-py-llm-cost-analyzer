"""Markdown and JSON rendering of reports.

Money is rounded to the cent in both output formats; shares are rendered as
percentages in Markdown and as fractions in JSON.
"""

from __future__ import annotations

import json

from .models import EndpointReport, Report

_HEADER = (
    "| Endpoint | Model(s) | Requests | Input Tokens | Cached Tokens | Output Tokens |"
    " Cost ($) | Share | Cache Save ($) | Batch Save ($) | Switch Save ($) | Switch Target |"
)
_SEPARATOR = "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"


def to_markdown(report: Report) -> str:
    """Render ``report`` as a Markdown table with a totals row."""
    lines = [
        "# LLM cost report",
        "",
        f"Price table version: {report.price_table_version}",
        "",
        _HEADER,
        _SEPARATOR,
    ]
    lines.extend(_endpoint_row(entry) for entry in report.endpoints)
    lines.append(_totals_row(report))
    lines.append("")
    lines.append(f"Estimated total savings: ${report.total_savings:.2f}")
    return "\n".join(lines) + "\n"


def to_json(report: Report) -> str:
    """Render ``report`` as JSON with money rounded to the cent."""
    data = {
        "price_table_version": report.price_table_version,
        "endpoints": [_endpoint_data(entry) for entry in report.endpoints],
        "totals": {
            "cost": round(report.total_cost, 2),
            "caching_savings": round(report.total_caching_savings, 2),
            "batch_savings": round(report.total_batch_savings, 2),
            "switch_savings": round(report.total_switch_savings, 2),
            "total_savings": round(report.total_savings, 2),
        },
    }
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def _endpoint_row(entry: EndpointReport) -> str:
    target = entry.switch_target if entry.switch_target is not None else "-"
    return (
        f"| {entry.endpoint} | {', '.join(entry.models)} | {entry.requests} |"
        f" {entry.input_tokens} | {entry.cached_tokens} | {entry.output_tokens} |"
        f" {entry.cost:.2f} | {entry.share:.1%} | {entry.caching_savings:.2f} |"
        f" {entry.batch_savings:.2f} | {entry.switch_savings:.2f} | {target} |"
    )


def _totals_row(report: Report) -> str:
    requests = sum(entry.requests for entry in report.endpoints)
    input_tokens = sum(entry.input_tokens for entry in report.endpoints)
    cached_tokens = sum(entry.cached_tokens for entry in report.endpoints)
    output_tokens = sum(entry.output_tokens for entry in report.endpoints)
    return (
        f"| **Total** |  | {requests} | {input_tokens} | {cached_tokens} | {output_tokens} |"
        f" **{report.total_cost:.2f}** | **100.0%** |"
        f" **{report.total_caching_savings:.2f}** | **{report.total_batch_savings:.2f}** |"
        f" **{report.total_switch_savings:.2f}** |  |"
    )


def _endpoint_data(entry: EndpointReport) -> dict[str, object]:
    return {
        "endpoint": entry.endpoint,
        "models": list(entry.models),
        "requests": entry.requests,
        "input_tokens": entry.input_tokens,
        "cached_tokens": entry.cached_tokens,
        "output_tokens": entry.output_tokens,
        "cost": round(entry.cost, 2),
        "share": round(entry.share, 4),
        "caching_savings": round(entry.caching_savings, 2),
        "batch_savings": round(entry.batch_savings, 2),
        "switch_savings": round(entry.switch_savings, 2),
        "switch_target": entry.switch_target,
    }
