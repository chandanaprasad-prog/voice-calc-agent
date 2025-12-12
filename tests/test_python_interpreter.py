"""Unit tests for PythonCodeInterpreter."""

import pytest
from src.tools.python_interpreter import PythonCodeInterpreter


def test_simple_calculation():
    """Test a simple arithmetic calculation."""
    interpreter = PythonCodeInterpreter()
    result = interpreter.execute("2 + 2")

    assert result["success"] is True
    assert result["result"] == 4


def test_calculation_with_variables():
    """Test calculation with variables."""
    interpreter = PythonCodeInterpreter()
    variables = {"x": 10, "y": 5}
    result = interpreter.execute("x * y", variables)

    assert result["success"] is True
    assert result["result"] == 50


def test_division():
    """Test division operation."""
    interpreter = PythonCodeInterpreter()
    result = interpreter.execute("100 / 4")

    assert result["success"] is True
    assert result["result"] == 25.0


def test_division_by_zero():
    """Test division by zero error handling."""
    interpreter = PythonCodeInterpreter()
    result = interpreter.execute("10 / 0")

    assert result["success"] is False
    assert result["error_type"] == "ZeroDivisionError"


def test_complex_expression():
    """Test a complex mathematical expression."""
    interpreter = PythonCodeInterpreter()
    result = interpreter.execute("(10 + 5) * 2 - 8")

    assert result["success"] is True
    assert result["result"] == 22


def test_builtin_functions():
    """Test allowed built-in functions."""
    interpreter = PythonCodeInterpreter()
    result = interpreter.execute("abs(-42)")

    assert result["success"] is True
    assert result["result"] == 42


def test_math_functions():
    """Test allowed math module functions."""
    interpreter = PythonCodeInterpreter()
    result = interpreter.execute("sqrt(16)")

    assert result["success"] is True
    assert result["result"] == 4.0
