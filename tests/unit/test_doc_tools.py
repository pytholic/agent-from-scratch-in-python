"""Tests for the document tools."""

import pytest

from agent_from_scratch.doc_tools import calculate


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        pytest.param("2 + 3 * 4", 14, id="precedence"),
        pytest.param("(2 + 3) * 4", 20, id="parentheses"),
        pytest.param("10 - 4 / 2", 8.0, id="subtract-and-divide"),
        pytest.param("-(+5) + 2", -3, id="unary-signs"),
        pytest.param("2 ** (3 + 7)", 1024, id="computed-exponent"),
        pytest.param("(130497 - 60922) / 60922 * 100", 114.20341, id="growth-percentage"),
    ],
)
def test_calculate_valid_expression_returns_value(expression: str, expected: float) -> None:
    assert calculate(expression) == pytest.approx(expected)


@pytest.mark.parametrize(
    "expression",
    [
        pytest.param("__import__('os')", id="call"),
        pytest.param("revenue + 1", id="name"),
        pytest.param("(1).real", id="attribute"),
        pytest.param("7 % 2", id="unlisted-operator"),
        pytest.param("True + 1", id="boolean"),
        pytest.param("'a' * 3", id="string"),
        pytest.param("193,737", id="thousands-separator"),
        pytest.param("2 +", id="syntax-error"),
    ],
)
def test_calculate_unsupported_input_raises_value_error(expression: str) -> None:
    with pytest.raises(ValueError):
        calculate(expression)


@pytest.mark.parametrize(
    "expression",
    [
        pytest.param("9 ** 9 ** 9", id="huge-exponent"),
        pytest.param("((9 ** 99) ** 99) ** 99", id="nested-base"),
    ],
)
def test_calculate_huge_power_raises_value_error(expression: str) -> None:
    with pytest.raises(ValueError):
        calculate(expression)


def test_calculate_division_by_zero_raises() -> None:
    with pytest.raises(ZeroDivisionError):
        calculate("1 / 0")
