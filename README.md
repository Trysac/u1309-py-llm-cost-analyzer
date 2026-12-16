# py-llm-cost-analyzer

[![PyPI version](https://img.shields.io/pypi/v/trysac-py-llm-cost-analyzer)](https://pypi.org/project/trysac-py-llm-cost-analyzer/)
[![License: MIT](https://img.shields.io/pypi/l/trysac-py-llm-cost-analyzer)](LICENSE)
[![CI](https://github.com/Trysac/u1309-py-llm-cost-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/Trysac/u1309-py-llm-cost-analyzer/actions/workflows/ci.yml)

Analyzer of multi-provider LLM JSONL logs estimating savings from prompt caching, batch and model switch per endpoint

## Problem

Describe in two or three sentences the concrete problem this utility solves, who hits it, and what
they do today without it. Replace this paragraph when the first real feature lands.

## Install

```sh
pip install trysac-py-llm-cost-analyzer
# or
uv add trysac-py-llm-cost-analyzer
```

Requires Python 3.11 or newer. No runtime dependencies.

## Usage

```python
import py_llm_cost_analyzer

# normalize() trims surrounding whitespace and lower-cases the text.
print(py_llm_cost_analyzer.normalize("  Hello World "))  # -> "hello world"

# Blank input is rejected explicitly instead of returning an empty string.
try:
    py_llm_cost_analyzer.normalize("   ")
except ValueError as exc:
    print(f"rejected: {exc}")
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/decisions/)
- [Testing](docs/TESTING.md) and [security](docs/SECURITY.md)
- [Project record](docs/PROJECT.md) and [stack](docs/STACK.md)
- [Changelog](CHANGELOG.md) and [contributing guide](CONTRIBUTING.md)

## License

[MIT](LICENSE) (c) 2026 Miguel Gomez
