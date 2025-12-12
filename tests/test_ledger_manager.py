"""Unit tests for LedgerManager."""

import pytest
from src.tools.ledger_manager import LedgerManager


def test_set_variable():
    """Test setting a variable."""
    ledger = LedgerManager()
    result = ledger.set_variable("test_var", 42)

    assert result["success"] is True
    assert result["variable"] == "TEST_VAR"
    assert result["value"] == 42


def test_get_variable():
    """Test getting a variable."""
    ledger = LedgerManager()
    ledger.set_variable("my_value", 100)

    result = ledger.get_variable("my_value")

    assert result["success"] is True
    assert result["value"] == 100


def test_get_nonexistent_variable():
    """Test getting a variable that doesn't exist."""
    ledger = LedgerManager()
    result = ledger.get_variable("nonexistent")

    assert result["success"] is False
    assert result["value"] is None


def test_clear_ledger():
    """Test clearing the ledger."""
    ledger = LedgerManager()
    ledger.set_variable("var1", 10)
    ledger.set_variable("var2", 20)

    result = ledger.clear_ledger()

    assert result["success"] is True
    assert result["cleared_count"] == 2
    assert len(ledger._ledger) == 0


def test_variable_case_insensitive():
    """Test that variable names are case-insensitive."""
    ledger = LedgerManager()
    ledger.set_variable("MyVar", 50)

    result = ledger.get_variable("myvar")
    assert result["success"] is True
    assert result["value"] == 50
