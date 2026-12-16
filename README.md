# trysac-py-llm-cost-analyzer

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

LLM bills grow without knowing which endpoint costs what or what caching or batch would save. `py-llm-cost-analyzer` reads JSONL request logs from several providers, normalizes usage and reports cost and estimated savings per endpoint.

## Installation

The repository prepares package metadata but does not upload to a registry. Install from a checkout:

```console
pip install .
```

Requires Python 3.11 or newer. The package has no runtime dependencies.

## Usage

```python
from pathlib import Path

from py_llm_cost_analyzer import analyze, default_price_table, parse_jsonl, to_markdown

records = parse_jsonl(Path("logs.txt").read_text(encoding="utf-8"))
report = analyze(records, default_price_table())
print(to_markdown(report))
```

Command line:

```console
python -m py_llm_cost_analyzer logs.txt --prices prices.json --format markdown
```

`--prices` selects a price-table JSON file; when omitted the bundled table is used. `--format` is `markdown` (default) or `json`. `--output` writes the report to a file instead of stdout. The CLI exits `0` on success and `2` on `CostAnalyzerError` or `OSError`.

## Log formats

The analyzer auto-detects three synthetic JSONL formats per line and normalizes input, output and cached tokens.

Anthropic-style:

```json
{"model": "model-sonnet", "endpoint": "/v1/messages", "usage": {"input_tokens": 1200, "output_tokens": 300, "cache_read_input_tokens": 800}, "prompt": "You are a helpful assistant. Summarize the quarterly report."}
```

OpenAI-style (`prompt_tokens_details.cached_tokens` is a subset of `prompt_tokens`; cached tokens greater than prompt tokens are rejected):

```json
{"model": "model-large", "endpoint": "/v1/chat/completions", "usage": {"prompt_tokens": 2000, "completion_tokens": 400, "prompt_tokens_details": {"cached_tokens": 500}}, "prompt": "Draft a release note.", "batch_eligible": true}
```

Generic:

```json
{"model": "model-mini", "endpoint": "/v1/generate", "input_tokens": 5000, "output_tokens": 1000, "cached_tokens": 0, "prompt": "Summarize this document.", "batch_eligible": true}
```

`batch_eligible` marks latency-tolerant calls that could run in a batch; it defaults to `false`. `prompt` is used to find repeated prefixes; a missing prompt is treated as an empty string and contributes no caching estimate. `model` and `endpoint` must be non-empty strings.

## Price table

The price table is a versioned JSON file with an effective date and a source per model:

```json
{
  "version": "2026.12.0",
  "models": {
    "model-sonnet": {
      "input_per_million": 3.0,
      "output_per_million": 15.0,
      "cached_input_per_million": 0.3,
      "batch_discount": 0.5,
      "effective_date": "2026-12-01",
      "source": "synthetic bundled example pricing"
    }
  }
}
```

`input_per_million` and `output_per_million` are required non-negative numbers. `effective_date` must be an ISO date (`YYYY-MM-DD`) and `source` a non-empty string. `cached_input_per_million` is optional; when absent or `null`, cached tokens are billed at the input price. `batch_discount` is optional, defaults to `0`, and must be in `[0, 1]`. The bundled price table contains clearly marked synthetic example prices, not real provider pricing; pass a different table with `--prices`.

## Public API

- `parse_line(line: str) -> LogRecord` and `parse_jsonl(text: str) -> list[LogRecord]` parse the three formats above. Blank lines are skipped; parse failures include the line number.
- `load_price_table(path) -> PriceTable`, `parse_price_table(text: str) -> PriceTable` and `default_price_table() -> PriceTable` load, validate and return an immutable price table.
- `analyze(records, prices) -> Report` groups records by endpoint and computes cost, share and estimated savings. It raises `UnknownModelError` when a record references a model that is not in the price table.
- `to_markdown(report) -> str` and `to_json(report) -> str` render reports. Money is rounded to the cent; Markdown renders share as a percentage and JSON renders it as a fraction.
- `main(argv=None) -> int` is the CLI entry point; `python -m py_llm_cost_analyzer` calls it.

Dataclasses: `LogRecord`, `PriceEntry`, `PriceTable`, `EndpointReport`, `Report` (with `Report.total_savings`). `input_tokens` on `LogRecord` counts uncached input tokens; `cached_tokens` counts tokens served from a prompt cache.

All library errors derive from `CostAnalyzerError` and carry a `code`: `ParseError` (`parse_error`), `LimitError` (`limit_exceeded`), `PriceTableError` (`price_table_error`) and `UnknownModelError` (`unknown_model`).

Limits enforced by the code:

| Limit | Value |
| --- | --- |
| `MAX_LINE_CHARS` | 1,000,000 |
| `MAX_PROMPT_CHARS` | 65,536 |
| `MAX_RECORDS` | 100,000 |
| `MAX_JSON_DEPTH` | 32 |
| `MAX_LOG_FILE_BYTES` | 64 MiB (checked by the CLI before reading) |
| `MAX_PRICE_MODELS` | 1,024 |
| `MAX_PRICE_TABLE_CHARS` | 1,048,576 |
| `MAX_MESSAGE_INPUT_CHARS` | 200 (parser and price-table error messages) |

## Report

Per endpoint the report shows cost, share of total cost and estimated savings from:

- prompt caching: the repeated common prompt prefix (estimated at 4 characters per token) could be served at the cached rate,
- batch: latency-tolerant calls flagged `batch_eligible` could run at the model's batch discount,
- a cheaper model switch: the cheapest alternative model in the table reprices the endpoint's token mix.

Money is rounded to the cent in both the Markdown and the JSON output. The Markdown table includes a totals row and an estimated total savings line.

## How to verify

```console
python -m pytest
python -m py_llm_cost_analyzer tests/fixtures/logs.txt --prices tests/fixtures/prices.json
```

The last command prints a report and exits with code 0 on success.

## Security

All parsing is offline; the code never calls a provider API or a live model. Untrusted logs are capped (`MAX_LINE_CHARS`, `MAX_PROMPT_CHARS`, `MAX_RECORDS`, `MAX_JSON_DEPTH`) and parser/price-table error messages clip offending input to 200 characters. See [docs/SECURITY.md](docs/SECURITY.md).

## License

MIT — see `LICENSE`.
