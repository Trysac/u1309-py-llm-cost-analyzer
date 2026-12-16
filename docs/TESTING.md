# Testing

## Running

```sh
python -m pytest
python -m py_llm_cost_analyzer tests/fixtures/logs.txt --prices tests/fixtures/prices.json
```

The second command exercises the CLI end to end and exits with code 0 when the report is produced.

## Policy

- Tests are deterministic and offline: they use recorded/local fixtures and never call a live model, provider API or remote service.
- The suite covers every exported function, including error paths and the typed error codes.
- Parser tests include adversarial probes for the named limits (oversized line, oversized prompt, too many records, JSON nesting depth).
- The hand-calculated fixture case pins the estimation formulas: total cost 3.36 with savings 0.03 (caching), 0.30 (batch) and 3.21 (switch), for total savings 3.54.
- Each bug fix starts with a test that reproduces it.

## Tiers

There is no conformance tier that contacts an external service. The package has no runtime dependencies, and the test suite uses local fixtures only.

## Layout

Tests live under `tests/`. Shared fixtures are in `tests/conftest.py`; the JSONL fixture is `tests/fixtures/logs.txt` (stored as `.txt` because `.jsonl` is not an allowed file type in this repository) and the price fixture is `tests/fixtures/prices.json`. Test modules cover parsing, price-table validation, analysis, report rendering and the CLI subprocess exit code.
