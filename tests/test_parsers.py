"""Tests for py_llm_cost_analyzer.parsers (all three log formats)."""

import json
from pathlib import Path

import pytest

from py_llm_cost_analyzer import parsers
from py_llm_cost_analyzer.errors import LimitError, ParseError

FIXTURES = Path(__file__).parent / "fixtures"

ANTHROPIC_STYLE = json.dumps(
    {
        "model": "model-sonnet",
        "endpoint": "/v1/messages",
        "usage": {"input_tokens": 1200, "output_tokens": 300, "cache_read_input_tokens": 800},
        "prompt": "You are a helpful assistant. Summarize the quarterly report.",
    }
)

OPENAI_STYLE = json.dumps(
    {
        "model": "model-large",
        "endpoint": "/v1/chat/completions",
        "usage": {
            "prompt_tokens": 2000,
            "completion_tokens": 400,
            "prompt_tokens_details": {"cached_tokens": 500},
        },
        "prompt": "Draft a release note.",
        "batch_eligible": True,
    }
)

GENERIC = json.dumps(
    {
        "model": "model-mini",
        "endpoint": "/v1/generate",
        "input_tokens": 5000,
        "output_tokens": 1000,
        "cached_tokens": 200,
        "prompt": "Summarize this document.",
        "batch_eligible": True,
    }
)


def test_parse_anthropic_style() -> None:
    record = parsers.parse_line(ANTHROPIC_STYLE)
    assert record.model == "model-sonnet"
    assert record.endpoint == "/v1/messages"
    assert record.input_tokens == 1200
    assert record.output_tokens == 300
    assert record.cached_tokens == 800
    assert record.batch_eligible is False


def test_parse_anthropic_style_defaults() -> None:
    line = json.dumps(
        {"model": "m", "endpoint": "/e", "usage": {"input_tokens": 5, "output_tokens": 6}}
    )
    record = parsers.parse_line(line)
    assert record.cached_tokens == 0
    assert record.prompt == ""
    assert record.batch_eligible is False


def test_parse_openai_style_normalizes_cached_subset() -> None:
    record = parsers.parse_line(OPENAI_STYLE)
    assert record.input_tokens == 1500
    assert record.cached_tokens == 500
    assert record.output_tokens == 400
    assert record.batch_eligible is True


def test_parse_openai_style_flat_cached_tokens() -> None:
    line = json.dumps(
        {
            "model": "m",
            "endpoint": "/e",
            "usage": {"prompt_tokens": 100, "completion_tokens": 10, "cached_tokens": 30},
        }
    )
    record = parsers.parse_line(line)
    assert record.input_tokens == 70
    assert record.cached_tokens == 30


def test_parse_openai_style_null_details() -> None:
    line = json.dumps(
        {
            "model": "m",
            "endpoint": "/e",
            "usage": {"prompt_tokens": 100, "completion_tokens": 10, "prompt_tokens_details": None},
        }
    )
    record = parsers.parse_line(line)
    assert record.cached_tokens == 0
    assert record.input_tokens == 100


def test_parse_openai_style_cached_exceeds_prompt() -> None:
    line = json.dumps(
        {
            "model": "m",
            "endpoint": "/e",
            "usage": {"prompt_tokens": 10, "completion_tokens": 1, "cached_tokens": 11},
        }
    )
    with pytest.raises(ParseError, match="cached tokens may not exceed"):
        parsers.parse_line(line)


def test_parse_generic_format() -> None:
    record = parsers.parse_line(GENERIC)
    assert record.model == "model-mini"
    assert record.input_tokens == 5000
    assert record.output_tokens == 1000
    assert record.cached_tokens == 200
    assert record.batch_eligible is True


def test_parse_generic_defaults_cached_tokens() -> None:
    line = json.dumps({"model": "m", "endpoint": "/e", "input_tokens": 3, "output_tokens": 4})
    record = parsers.parse_line(line)
    assert record.cached_tokens == 0


def test_invalid_json() -> None:
    with pytest.raises(ParseError, match="invalid JSON"):
        parsers.parse_line("{not json")


def test_root_must_be_object() -> None:
    with pytest.raises(ParseError, match="JSON object"):
        parsers.parse_line("[1, 2]")


def test_usage_must_be_object() -> None:
    with pytest.raises(ParseError, match="usage"):
        parsers.parse_line(json.dumps({"usage": 5}))


def test_usage_with_unknown_keys() -> None:
    with pytest.raises(ParseError, match="unrecognized usage object"):
        parsers.parse_line(json.dumps({"usage": {"foo": 1}}))


def test_missing_usage_token_field() -> None:
    line = json.dumps({"model": "m", "endpoint": "/e", "usage": {"input_tokens": 1}})
    with pytest.raises(ParseError, match=r"usage\.output_tokens"):
        parsers.parse_line(line)


def test_missing_generic_input_tokens() -> None:
    line = json.dumps({"model": "m", "endpoint": "/e", "output_tokens": 1})
    with pytest.raises(ParseError, match="input_tokens"):
        parsers.parse_line(line)


def test_missing_model() -> None:
    line = json.dumps({"endpoint": "/e", "input_tokens": 1, "output_tokens": 1})
    with pytest.raises(ParseError, match="model"):
        parsers.parse_line(line)


def test_missing_endpoint() -> None:
    line = json.dumps({"model": "m", "input_tokens": 1, "output_tokens": 1})
    with pytest.raises(ParseError, match="endpoint"):
        parsers.parse_line(line)


@pytest.mark.parametrize("field", ["input_tokens", "output_tokens"])
def test_negative_tokens_rejected(field: str) -> None:
    payload = {"model": "m", "endpoint": "/e", "input_tokens": 1, "output_tokens": 1}
    payload[field] = -1
    with pytest.raises(ParseError, match="negative"):
        parsers.parse_line(json.dumps(payload))


def test_token_fields_must_be_integers() -> None:
    payload = {"model": "m", "endpoint": "/e", "input_tokens": "1", "output_tokens": 1}
    with pytest.raises(ParseError, match="integer"):
        parsers.parse_line(json.dumps(payload))


def test_token_fields_reject_booleans() -> None:
    payload = {"model": "m", "endpoint": "/e", "input_tokens": True, "output_tokens": 1}
    with pytest.raises(ParseError, match="integer"):
        parsers.parse_line(json.dumps(payload))


def test_prompt_must_be_string() -> None:
    payload = {"model": "m", "endpoint": "/e", "input_tokens": 1, "output_tokens": 1, "prompt": 7}
    with pytest.raises(ParseError, match="prompt"):
        parsers.parse_line(json.dumps(payload))


def test_batch_eligible_must_be_boolean() -> None:
    payload = {
        "model": "m",
        "endpoint": "/e",
        "input_tokens": 1,
        "output_tokens": 1,
        "batch_eligible": "yes",
    }
    with pytest.raises(ParseError, match="batch_eligible"):
        parsers.parse_line(json.dumps(payload))


def test_line_length_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parsers, "MAX_LINE_CHARS", 10)
    with pytest.raises(LimitError, match="10 characters"):
        parsers.parse_line("x" * 11)


def test_prompt_length_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parsers, "MAX_PROMPT_CHARS", 4)
    payload = {
        "model": "m",
        "endpoint": "/e",
        "input_tokens": 1,
        "output_tokens": 1,
        "prompt": "abcdef",
    }
    with pytest.raises(LimitError, match="prompt"):
        parsers.parse_line(json.dumps(payload))


def test_json_depth_limit() -> None:
    deep = '{"a": ' * 40 + "1" + "}" * 40
    with pytest.raises(LimitError, match="nesting"):
        parsers.parse_line(deep)


def test_json_depth_within_limit_parses() -> None:
    payload = json.loads(GENERIC)
    payload["extra"] = json.loads('{"a": ' * 30 + "1" + "}" * 30)
    record = parsers.parse_line(json.dumps(payload))
    assert record.model == "model-mini"


def test_braces_inside_strings_do_not_count_as_nesting() -> None:
    payload = {
        "model": "m",
        "endpoint": "/e",
        "input_tokens": 1,
        "output_tokens": 1,
        "prompt": 'a "quoted } { deep string',
    }
    record = parsers.parse_line(json.dumps(payload))
    assert record.prompt.startswith("a ")


def test_parse_jsonl_skips_blank_lines() -> None:
    text = f"\n{ANTHROPIC_STYLE}\n\n{GENERIC}\n \n"
    records = parsers.parse_jsonl(text)
    assert len(records) == 2


def test_parse_jsonl_reports_line_numbers() -> None:
    text = f"{ANTHROPIC_STYLE}\n{{bad"
    with pytest.raises(ParseError, match="line 2"):
        parsers.parse_jsonl(text)


def test_parse_jsonl_record_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parsers, "MAX_RECORDS", 2)
    with pytest.raises(LimitError, match="records"):
        parsers.parse_jsonl("\n".join([GENERIC, GENERIC, GENERIC]))


def test_parse_jsonl_wraps_line_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parsers, "MAX_LINE_CHARS", 5)
    with pytest.raises(LimitError, match="line 1"):
        parsers.parse_jsonl(GENERIC)


def test_fixture_logs_parse() -> None:
    records = parsers.parse_jsonl((FIXTURES / "logs.txt").read_text(encoding="utf-8"))
    assert [record.endpoint for record in records] == [
        "/v1/messages",
        "/v1/messages",
        "/v1/chat/completions",
        "/v1/generate",
    ]
    assert {record.model for record in records} == {"model-sonnet", "model-large", "model-mini"}
