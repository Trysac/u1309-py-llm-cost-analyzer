"""Parsers for the three supported synthetic JSONL log formats.

The analyzer accepts request logs in an Anthropic-style format, an
OpenAI-style format and a generic format. All three normalize into the same
:class:`~py_llm_cost_analyzer.models.LogRecord` with uncached input tokens,
cached tokens and output tokens. Untrusted input is capped by named limits.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from .errors import CostAnalyzerError, LimitError, ParseError, clip_input
from .models import LogRecord

MAX_LINE_CHARS = 1_000_000
MAX_PROMPT_CHARS = 65_536
MAX_RECORDS = 100_000
MAX_JSON_DEPTH = 32
MAX_LOG_FILE_BYTES = 64 * 1024 * 1024


def parse_jsonl(text: str) -> list[LogRecord]:
    """Parse JSONL text into normalized log records.

    Blank lines are skipped. Raises :class:`LimitError` when the text holds
    more than ``MAX_RECORDS`` records; parse failures are re-raised with the
    offending line number.
    """
    records: list[LogRecord] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        if len(records) >= MAX_RECORDS:
            raise LimitError(f"input holds more than {MAX_RECORDS} records")
        try:
            records.append(parse_line(line))
        except CostAnalyzerError as exc:
            raise type(exc)(f"line {lineno}: {exc}") from exc
    return records


def parse_line(line: str) -> LogRecord:
    """Parse a single JSONL line into a normalized log record.

    The format is detected automatically: a ``usage`` object with
    ``input_tokens`` is Anthropic-style, one with ``prompt_tokens`` is
    OpenAI-style, and a flat object with ``input_tokens`` is the generic
    format.
    """
    if len(line) > MAX_LINE_CHARS:
        raise LimitError(f"log line exceeds {MAX_LINE_CHARS} characters")
    try:
        payload = _loads_limited(line)
    except json.JSONDecodeError as exc:
        raise ParseError(f"invalid JSON in log line: {clip_input(line)}") from exc
    if not isinstance(payload, dict):
        raise ParseError(f"log line must be a JSON object: {clip_input(line)}")
    if "usage" in payload:
        usage = payload["usage"]
        if not isinstance(usage, dict):
            raise ParseError("field 'usage' must be a JSON object")
        if "input_tokens" in usage:
            return _parse_anthropic_style(payload, usage)
        if "prompt_tokens" in usage:
            return _parse_openai_style(payload, usage)
        raise ParseError(
            "unrecognized usage object; expected input_tokens (Anthropic-style) "
            "or prompt_tokens (OpenAI-style)"
        )
    return _parse_generic(payload)


def _parse_anthropic_style(payload: dict[str, Any], usage: Mapping[str, Any]) -> LogRecord:
    input_tokens = _token(usage, "input_tokens", "usage.input_tokens")
    output_tokens = _token(usage, "output_tokens", "usage.output_tokens")
    cached_tokens = _token(
        usage, "cache_read_input_tokens", "usage.cache_read_input_tokens", default=0
    )
    return _build_record(payload, input_tokens, output_tokens, cached_tokens)


def _parse_openai_style(payload: dict[str, Any], usage: Mapping[str, Any]) -> LogRecord:
    prompt_tokens = _token(usage, "prompt_tokens", "usage.prompt_tokens")
    output_tokens = _token(usage, "completion_tokens", "usage.completion_tokens")
    cached_tokens = _token(usage, "cached_tokens", "usage.cached_tokens", default=0)
    details = usage.get("prompt_tokens_details")
    if isinstance(details, dict):
        cached_tokens = _token(
            details,
            "cached_tokens",
            "usage.prompt_tokens_details.cached_tokens",
            default=cached_tokens,
        )
    if cached_tokens > prompt_tokens:
        raise ParseError("cached tokens may not exceed prompt tokens")
    return _build_record(payload, prompt_tokens - cached_tokens, output_tokens, cached_tokens)


def _parse_generic(payload: dict[str, Any]) -> LogRecord:
    input_tokens = _token(payload, "input_tokens", "input_tokens")
    output_tokens = _token(payload, "output_tokens", "output_tokens")
    cached_tokens = _token(payload, "cached_tokens", "cached_tokens", default=0)
    return _build_record(payload, input_tokens, output_tokens, cached_tokens)


def _build_record(
    payload: Mapping[str, Any],
    input_tokens: int,
    output_tokens: int,
    cached_tokens: int,
) -> LogRecord:
    model = _text(payload, "model")
    endpoint = _text(payload, "endpoint")
    prompt = payload.get("prompt", "")
    if not isinstance(prompt, str):
        raise ParseError("field 'prompt' must be a string")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise LimitError(f"prompt exceeds {MAX_PROMPT_CHARS} characters")
    batch_eligible = payload.get("batch_eligible", False)
    if not isinstance(batch_eligible, bool):
        raise ParseError("field 'batch_eligible' must be a boolean")
    return LogRecord(
        model=model,
        endpoint=endpoint,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        prompt=prompt,
        batch_eligible=batch_eligible,
    )


def _token(mapping: Mapping[str, Any], key: str, label: str, default: int | None = None) -> int:
    if key not in mapping:
        if default is None:
            raise ParseError(f"missing required field {label!r}")
        return default
    value = mapping[key]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ParseError(f"field {label!r} must be an integer")
    if value < 0:
        raise ParseError(f"field {label!r} must not be negative")
    return value


def _text(mapping: Mapping[str, Any], key: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value:
        raise ParseError(f"field {key!r} must be a non-empty string")
    return value


def _loads_limited(text: str) -> Any:
    """Decode JSON while enforcing ``MAX_JSON_DEPTH`` nesting levels."""
    _check_depth(text)
    try:
        return json.loads(text)
    except RecursionError as exc:  # pragma: no cover - backstop for the depth scan
        raise LimitError(f"JSON nesting exceeds {MAX_JSON_DEPTH} levels") from exc


def _check_depth(text: str) -> None:
    """Count JSON nesting outside of strings and reject too-deep documents."""
    depth = 0
    in_string = False
    escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise LimitError(f"JSON nesting exceeds {MAX_JSON_DEPTH} levels")
        elif char in "]}":
            depth = max(depth - 1, 0)
