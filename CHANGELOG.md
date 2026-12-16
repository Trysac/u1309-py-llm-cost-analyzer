# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Added JSONL log parsers for three synthetic formats (Anthropic-style, OpenAI-style, generic) with normalized input/output/cached tokens, a versioned price table with date and source per model, per-endpoint cost/share/savings reports (prompt caching, batch, cheaper model switch), Markdown and JSON output, and a CLI that exits 0 on success.
- Initial project structure from the factory utility template.
