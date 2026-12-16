# Project record

## Objective

Analyzer of multi-provider LLM JSONL logs estimating savings from prompt caching, batch and model switch per endpoint. The tool reads JSONL request logs from several providers, normalizes usage and reports cost and estimated savings per endpoint.

## Scope

In scope:

- Parsers for three synthetic log formats (Anthropic-style, OpenAI-style and a generic one) that normalize input, output and cached tokens.
- A versioned price table file with an effective date and source per model, plus a bundled table of clearly marked synthetic example prices.
- A per-endpoint report with cost, share and estimated savings from prompt caching (repeated prefixes), batch (latency-tolerant calls) and a cheaper model switch.
- A hand-calculated fixture case that matches the report totals to the cent.
- Markdown and JSON output, and a CLI that exits with code 0 on success.

Out of scope:

- Live provider API calls, model calls, price fetching and validation that prices are real or current.
- Multi-user service operation, authentication, storage, dashboards and scheduling.
- Non-JSONL input formats.
- Third-party runtime dependencies.

## Timeline

| Date | Event |
|---|---|
| 2026 | Repository created from the factory utility template. |

## Effort metrics

Measured values only; a value that has not been measured stays "pending measurement".

| Metric | Value |
|---|---|
| Tokens (input / output) | 1445793 / 295836 |
| Hours (human) | pending measurement |
| Cost (USD) | 0.8438 |

## Factory run u1309 (measured from API usage)

| Date (UTC) | Phase | Model | Batch | Input | Output | Cache write | Cache read | Cost (USD) |
|---|---|---|---|---|---|---|---|---|
| 2026-12-15 | generation | deepseek-v4.1-flash-1017 | yes | 3944 | 106408 | 0 | 0 | 0.1289 |
| 2026-12-15 | generation | deepseek-v4.1-flash-1017 | yes | 3691 | 41479 | 0 | 0 | 0.0509 |
| 2026-12-16 | generation | glm-5.3 | yes | 2444 | 88849 | 0 | 1344 | 0.3947 |
| 2026-12-16 | fix-1 | glm-5.3 | no | 56954 | 574 | 0 | 37568 | 0.0920 |
| 2026-12-16 | audit | deepseek-v4.1-flash-1017 | no | 250828 | 43995 | 0 | 1002880 | 0.1341 |
| 2026-12-16 | docs | deepseek-v4.1-flash-1017 | no | 86140 | 14531 | 0 | 0 | 0.0433 |

Total: $0.8438. Prices: huawei line, as measured by its adapter. Providers serve the current version of each model id, so the date tells which version answered; versions, launch stages and price sources per line are in the factory's model register (docs/MODELS.md).

### Run summary

| Field | Value |
|---|---|
| Configuration | config-1 |
| Generation model | glm-5.3 |
| Generation effort | high |
| Fix rounds | 1 |
| Elapsed (queue to ready) | 456.8 min |

| Round | Gate results |
|---|---|
| 0 | lint failed |
| 1 | lint ok, format ok, types ok, security ok, semgrep ok, conformance ok, tests ok, docs ok, secrets ok, audit ok, osv ok |
