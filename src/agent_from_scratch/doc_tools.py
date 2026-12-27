"""Defines the tools the agent uses to search and read documents and to do arithmetic.

Created by @pytholic on 2026.12.27
"""

import ast
import operator

MAX_POWER_BITS = 10_000

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculate(expression: str) -> int | float:
    """Calculates a mathematical expression and returns the result.

    The expression can contain numbers, parentheses, and the operators in OPERATORS:
    +, -, *, /, **.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid expression: {expression}") from e
    return _evaluate(tree.body)


def _evaluate(node: ast.expr) -> int | float:
    """Returns the value of an arithmetic syntax tree node."""
    match node:
        case ast.Constant(value=int() | float() as value) if not isinstance(value, bool):
            return value
        case ast.BinOp(left=left, op=op, right=right) if type(op) in OPERATORS:
            left_value, right_value = _evaluate(left), _evaluate(right)
            if isinstance(op, ast.Pow):
                _check_power_size(left_value, right_value)
            return OPERATORS[type(op)](left_value, right_value)
        case ast.UnaryOp(op=op, operand=operand) if type(op) in OPERATORS:
            return OPERATORS[type(op)](_evaluate(operand))
        case _:
            raise ValueError(f"Unsupported syntax: {ast.unparse(node)}")


def _check_power_size(base: int | float, exponent: int | float) -> None:
    """Raises ValueError if an integer power would be too large to compute."""
    if isinstance(base, int) and isinstance(exponent, int):
        if base.bit_length() * exponent > MAX_POWER_BITS:
            raise ValueError("Power is too large to compute. Use a smaller base or exponent.")
