"""Command-line interface for the analyzer."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .analysis import analyze
from .errors import CostAnalyzerError, LimitError
from .parsers import MAX_LOG_FILE_BYTES, parse_jsonl
from .prices import default_price_table, load_price_table
from .report import to_json, to_markdown


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return the process exit code (0 on success)."""
    parser = argparse.ArgumentParser(
        prog="py-llm-cost-analyzer",
        description=(
            "Analyze multi-provider LLM JSONL logs and report cost and estimated "
            "savings per endpoint."
        ),
    )
    parser.add_argument("logs", type=Path, help="path to a JSONL request log file")
    parser.add_argument(
        "--prices", type=Path, default=None, help="price table JSON file (default: bundled table)"
    )
    parser.add_argument(
        "--format", choices=("markdown", "json"), default="markdown", help="output format"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="write the report to a file instead of stdout",
    )
    args = parser.parse_args(argv)

    try:
        table = load_price_table(args.prices) if args.prices is not None else default_price_table()
        if args.logs.stat().st_size > MAX_LOG_FILE_BYTES:
            raise LimitError(f"log file exceeds {MAX_LOG_FILE_BYTES} bytes")
        records = parse_jsonl(args.logs.read_text(encoding="utf-8"))
        report = analyze(records, table)
        rendered = to_json(report) if args.format == "json" else to_markdown(report)
    except CostAnalyzerError as exc:
        print(f"error: {exc} (code: {exc.code})", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.output is not None:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0
