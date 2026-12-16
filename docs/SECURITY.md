# Security notes

## Threat model

The analyzer processes untrusted JSONL logs and price-table JSON offline. It has no network access, no runtime dependencies and never calls a provider API or a live model.

Defended:

- **Oversized log lines and prompts**: `parse_line` rejects lines above `MAX_LINE_CHARS` (1,000,000) and `_build_record` rejects prompts above `MAX_PROMPT_CHARS` (65,536) with `LimitError`.
- **Too many records**: `parse_jsonl` rejects input that would exceed `MAX_RECORDS` (100,000).
- **Deep JSON**: `_loads_limited` rejects JSON nesting above `MAX_JSON_DEPTH` (32).
- **Oversized log files**: the CLI checks `MAX_LOG_FILE_BYTES` (64 MiB) before reading the log file.
- **Oversized price tables**: `parse_price_table` enforces `MAX_PRICE_TABLE_CHARS` (1,048,576) and `MAX_PRICE_MODELS` (1,024).
- **Malformed input**: parsing and price-table validation raise typed `CostAnalyzerError` subclasses with stable codes (`parse_error`, `limit_exceeded`, `price_table_error`, `unknown_model`).
- **Large inputs in messages**: parser and price-table validation use `clip_input`; those error messages never echo more than `MAX_MESSAGE_INPUT_CHARS` (200) characters of offending input.
- **Unsafe execution**: the code does not use `eval`, `exec` or unsafe deserialization; JSON is parsed with `json.loads` after depth capping.
- **Shared price-table mutation**: loaded price tables expose entries through `types.MappingProxyType`.

Not defended:

- **Trusted paths and output overwrite**: the CLI trusts caller-supplied `logs`, `--prices` and `--output` paths. `--output` can overwrite any file the process can write; there is no path sandbox, symlink protection or confirmation step.
- **Authentication and authorization**: the library and CLI have no user model, access control or rate limiting.
- **Resource use within the caps**: inputs below the named limits can still consume CPU and memory proportionally to their size; there is no time limit or per-record budget beyond the caps.
- **Price correctness**: the price table is validated for required fields and value ranges only. The bundled table is synthetic example pricing, not real provider pricing, and the code does not verify that supplied prices are current or authoritative.
- **Semantic token validation**: OpenAI-style parsing rejects cached tokens greater than prompt tokens. Anthropic-style and generic inputs are not checked for inconsistent token relationships beyond type and non-negative checks.
- **Prompt confidentiality**: `LogRecord.prompt` retains the prompt string in memory for prefix analysis. Reports do not print prompts, but the library does not redact or encrypt them.
- **Unclipped model names in `UnknownModelError`**: that error formats the model name without `clip_input`.

To report a vulnerability, use the repository's private vulnerability reporting channel and include only the minimum reproducing input; do not attach secrets or proprietary logs.

## Publishing

No publishing credentials are present in the code. Package metadata and build steps are prepared, but the code does not upload to a registry.
