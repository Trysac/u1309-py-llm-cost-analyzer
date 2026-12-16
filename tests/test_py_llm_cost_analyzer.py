"""Public API surface tests for py_llm_cost_analyzer."""

import py_llm_cost_analyzer as package


def test_version() -> None:
    assert package.__version__ == "0.1.0"


def test_all_exports_resolve() -> None:
    for name in package.__all__:
        assert getattr(package, name) is not None


def test_all_has_no_duplicates() -> None:
    assert len(package.__all__) == len(set(package.__all__))
