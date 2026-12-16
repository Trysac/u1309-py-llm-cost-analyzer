"""Tests for py_llm_cost_analyzer.cli (exit code 0 on success)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from py_llm_cost_analyzer import cli
from py_llm_cost_analyzer.cli import main

FIXTURES = Path(__file__).parent / "fixtures"
LOGS = FIXTURES / "logs.txt"
PRICES = FIXTURES / "prices.json"


def test_markdown_to_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    code = main([str(LOGS), "--prices", str(PRICES)])
    assert code == 0
    out = capsys.readouterr().out
    assert "LLM cost report" in out
    assert "/v1/messages" in out


def test_json_to_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    code = main([str(LOGS), "--prices", str(PRICES), "--format", "json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["price_table_version"] == "2026.12.0-test"
    assert payload["totals"]["cost"] == 0.02


def test_output_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "report.md"
    assert main([str(LOGS), "--prices", str(PRICES), "--output", str(target)]) == 0
    assert "LLM cost report" in target.read_text(encoding="utf-8")
    assert capsys.readouterr().out == ""


def test_default_price_table(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(LOGS)]) == 0
    assert "Price table version: 2026.12.0" in capsys.readouterr().out


def test_missing_logs_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "nope.txt")]) == 2
    assert capsys.readouterr().err.startswith("error:")


def test_unknown_model_exit_code(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    logs = tmp_path / "logs.txt"
    logs.write_text(
        '{"model": "mystery", "endpoint": "/e", "input_tokens": 1, "output_tokens": 1}\n',
        encoding="utf-8",
    )
    assert main([str(logs), "--prices", str(PRICES)]) == 2
    assert "unknown_model" in capsys.readouterr().err


def test_invalid_price_table_exit_code(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "prices.json"
    bad.write_text("{}", encoding="utf-8")
    assert main([str(LOGS), "--prices", str(bad)]) == 2
    assert "price_table_error" in capsys.readouterr().err


def test_log_file_size_limit(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "MAX_LOG_FILE_BYTES", 10)
    assert main([str(LOGS), "--prices", str(PRICES)]) == 2
    assert "limit_exceeded" in capsys.readouterr().err


def test_rejects_unknown_format() -> None:
    with pytest.raises(SystemExit) as excinfo:
        main([str(LOGS), "--format", "xml"])
    assert excinfo.value.code == 2


def test_cli_exit_code_0_on_success() -> None:
    """The CLI exits with code 0 on success when run as a module."""
    result = subprocess.run(
        [sys.executable, "-m", "py_llm_cost_analyzer", str(LOGS), "--prices", str(PRICES)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "LLM cost report" in result.stdout
