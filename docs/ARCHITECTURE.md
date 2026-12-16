# Architecture

## Overview

`py-llm-cost-analyzer` reads JSONL request logs in three synthetic formats (an Anthropic-style format, an OpenAI-style format and a generic one), normalizes usage into provider-independent `LogRecord` objects, prices them against a versioned price table and reports cost, cost share and estimated savings per endpoint. All processing is offline; the package has no runtime dependencies and never calls a provider API or a live model.

## Module map

| Module | Responsibility |
| --- | --- |
| `py_llm_cost_analyzer.errors` | Typed error hierarchy with stable machine-readable codes; `clip_input` caps parser and price-table message input at 200 characters |
| `py_llm_cost_analyzer.models` | Immutable dataclasses: `LogRecord`, `PriceEntry`, `PriceTable`, `EndpointReport`, `Report` |
| `py_llm_cost_analyzer.parsers` | Format detection, token normalization and size/depth limits |
| `py_llm_cost_analyzer.prices` | Loading and validation of versioned price tables; immutable result via `types.MappingProxyType` |
| `py_llm_cost_analyzer.analysis` | Cost, share and savings estimation |
| `py_llm_cost_analyzer.report` | Markdown and JSON rendering |
| `py_llm_cost_analyzer.cli` | Command-line interface (exit code 0 on success, 2 on `CostAnalyzerError` or `OSError`) |

## Data flow

1. `parse_jsonl` splits the log text into lines; `parse_line` detects each line's format and normalizes it into a `LogRecord` with uncached input tokens, cached tokens and output tokens.
2. `analyze` groups records by endpoint, verifies every referenced model exists in the price table with `PriceTable.get`, prices every record and computes cost, share and the three savings estimates.
3. `to_markdown` / `to_json` render the report; the CLI writes it to stdout or to `--output`.

Anthropic-style lines use `usage.input_tokens`, `usage.output_tokens` and optional `usage.cache_read_input_tokens` (default `0`). OpenAI-style lines use `usage.prompt_tokens`, `usage.completion_tokens` and cached tokens from `usage.cached_tokens` or `usage.prompt_tokens_details.cached_tokens`; uncached input is `prompt_tokens - cached_tokens`, and cached tokens greater than prompt tokens are rejected. Generic lines use flat `input_tokens`, `output_tokens` and optional `cached_tokens` (default `0`).

## Estimation model

- Cost per record: `(input_tokens * input_per_million + cached_tokens * cached_price + output_tokens * output_per_million) / 1_000_000`. `cached_price` is `cached_input_per_million` when present, otherwise `input_per_million`.
- Prompt caching (repeated prefixes): per endpoint and model group with at least two records, the longest common prompt prefix is measured, `prefix_tokens = len(prefix) // CHARS_PER_TOKEN` with `CHARS_PER_TOKEN = 4`. Savings apply only when `cached_input_per_million` is present and lower than `input_per_million`: `(len(group) - 1) * prefix_tokens * (input_per_million - cached_input_per_million) / 1_000_000`.
- Batch (latency-tolerant calls): records flagged `batch_eligible` add `record_cost * batch_discount` to the endpoint's batch savings.
- Cheaper model switch: for each model group, the aggregate token mix is repriced against every other model in the price table; the cheapest alternative is kept, and a positive difference between current cost and that alternative is added to switch savings. The endpoint's `switch_target` is the alternative that produced the largest positive saving across its models.
- Share: after all endpoint costs are summed, each endpoint share is `cost / total_cost`, or `0.0` when total cost is zero.

A hand-calculated fixture case in `tests/conftest.py` pins these formulas: total cost 3.36 with savings 0.03 (caching), 0.30 (batch) and 3.21 (switch), for total savings 3.54, matching the report totals to the cent.

Rendering rounds money to the cent in both formats. Markdown renders share as a percentage with one decimal and includes a totals row; JSON renders share as a fraction and rounds `cost`, `caching_savings`, `batch_savings` and `switch_savings` to two decimals.

## Limits

| Limit | Value |
| --- | --- |
| `MAX_LINE_CHARS` | 1,000,000 |
| `MAX_PROMPT_CHARS` | 65,536 |
| `MAX_RECORDS` | 100,000 |
| `MAX_JSON_DEPTH` | 32 |
| `MAX_LOG_FILE_BYTES` | 64 MiB (CLI checks before reading) |
| `MAX_PRICE_MODELS` | 1,024 |
| `MAX_PRICE_TABLE_CHARS` | 1,048,576 |
| `MAX_MESSAGE_INPUT_CHARS` | 200 |

Exceeding a limit raises `LimitError` (code `limit_exceeded`); malformed input raises `ParseError` (code `parse_error`); a bad price table raises `PriceTableError` (code `price_table_error`); an unpriced model raises `UnknownModelError` (code `unknown_model`). All derive from `CostAnalyzerError`.

## Decisions

- Money is computed in plain floats and rounded only at render time, so both output formats agree to the cent.
- The bundled price table uses clearly marked synthetic example prices (each entry's `source` says so); it is not real provider pricing.
- Parser and price-table validation use `clip_input` so parser and price-table error messages never echo more than 200 characters of offending input. `UnknownModelError` formats the model name without that clipping.
- The price table is immutable after loading (`types.MappingProxyType`), so shared tables cannot be mutated by one caller.
- The package uses only the Python standard library at runtime; the analyzer does not fetch prices or call provider APIs.
