# py-llm-cost-analyzer

Analyzer of multi-provider LLM JSONL logs estimating savings from prompt caching, batch and model switch per endpoint.

## What it does

LLM bills grow without knowing which endpoint costs what or what caching or batch would save. This tool reads JSONL request logs in three synthetic formats (Anthropic-style, OpenAI-style and a generic one), normalizes input, output and cached tokens, prices them with a versioned price table (an effective date and a source per model) and reports, per endpoint: cost, share of total cost, and estimated savings from prompt caching (repeated prefixes), batch (latency-tolerant calls) and a cheaper model switch. Output is Markdown or JSON, and the CLI exits with code 0 on success.

## Quick start

```console
pip install "git+https://github.com/Trysac/u1309-py-llm-cost-analyzer"
python -m py_llm_cost_analyzer logs.txt --prices prices.json
```

## Documentation

- [README](../README.md) — usage, log formats and the price table format
- [Architecture](ARCHITECTURE.md) — module map and estimation model
- [Security](SECURITY.md) — handling of untrusted logs

## License

MIT.
