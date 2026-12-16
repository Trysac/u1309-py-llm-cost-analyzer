# Stack

## Used

| Tool | Why |
| --- | --- |
| Python >= 3.11 | The code uses `from __future__ import annotations`, `str | None`, frozen dataclasses and `collections.abc` types. |
| Python standard library | No runtime dependencies: `argparse`, `json`, `dataclasses`, `pathlib`, `datetime`, `types`, `typing` and `collections.abc` cover parsing, pricing, modeling and the CLI. |
| pytest | Test runner for the offline suite under `tests/`; fixtures are local JSONL and price-table files. |
| Local fixtures | `tests/fixtures/logs.txt` and price-table fixtures; no live model or remote service is used. |

## Discarded

| Tool | Why not |
| --- | --- |
| Provider SDKs / API clients | The analyzer reads request logs offline; it does not call a provider API or a live model. |
| Third-party runtime dependencies | `allowed_dependencies` is empty; the package uses the standard library only. |
| Remote-service tests | The package has no Redis, Kafka or PostgreSQL dependency; tests use local fixtures and run offline. |
| Real provider pricing in the bundled table | The bundled price table contains clearly marked synthetic example prices, not real provider pricing. |
