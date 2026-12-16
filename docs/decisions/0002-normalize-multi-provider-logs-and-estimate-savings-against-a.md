# Normalize multi-provider logs and estimate savings against a versioned price table

Status: accepted (generated, pending human review)

## Context

The tool must read JSONL request logs from several providers (three synthetic formats), normalize usage, and report cost and estimated savings per endpoint from prompt caching, batch and model switching, fully offline, with typed errors and named input limits, and without runtime dependencies.

## Decision

Parse each line into one provider-independent LogRecord (uncached input, cached and output tokens) with automatic format detection; price records from a versioned JSON price table carrying an effective date and source per model (cached price and batch discount optional); estimate caching savings from the repeated common prompt prefix (4 characters per token, every request after the first), batch savings from records flagged latency-tolerant at the model's batch discount, and switch savings by repricing each endpoint's token mix with the cheapest alternative model; enforce named size and depth limits through a single typed error hierarchy with stable machine-readable codes; render Markdown and JSON rounded to the cent.

## Consequences

Adding a log format means adding one parser; savings are heuristic estimates, not invoices; the bundled price table uses clearly marked synthetic prices so no real provider pricing is claimed; all limits are named constants and every failure carries a stable code, making the CLI and library safe on untrusted logs.
