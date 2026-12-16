"""Analyze multi-provider LLM JSONL logs: cost and estimated savings per endpoint.

The library parses three synthetic JSONL request-log formats (an Anthropic-style
format, an OpenAI-style format and a generic one), normalizes input, output and
cached tokens, prices them with a versioned price table and reports cost, cost
share and estimated savings from prompt caching (repeated prefixes), batch
(latency-tolerant calls) and a cheaper model switch, per endpoint, as Markdown
or JSON.
"""

from __future__ import annotations

from .analysis import analyze
from .cli import main
from .errors import (
    CostAnalyzerError,
    LimitError,
    ParseError,
    PriceTableError,
    UnknownModelError,
)
from .models import EndpointReport, LogRecord, PriceEntry, PriceTable, Report
from .parsers import parse_jsonl, parse_line
from .prices import default_price_table, load_price_table, parse_price_table
from .report import to_json, to_markdown

__all__ = [
    "CostAnalyzerError",
    "EndpointReport",
    "LimitError",
    "LogRecord",
    "ParseError",
    "PriceEntry",
    "PriceTable",
    "PriceTableError",
    "Report",
    "UnknownModelError",
    "__version__",
    "analyze",
    "default_price_table",
    "load_price_table",
    "main",
    "parse_jsonl",
    "parse_line",
    "parse_price_table",
    "to_json",
    "to_markdown",
]

__version__ = "0.1.0"
