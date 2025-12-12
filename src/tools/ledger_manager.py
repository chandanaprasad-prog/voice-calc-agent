"""LedgerManager tool for managing named variables and their values."""

from typing import Any, Dict, Optional
from datetime import datetime

from src.logger import setup_logger

logger = setup_logger(__name__)


class LedgerManager:
    """
    Manages a ledger of named variables for the session.

    The ledger stores user-defined variables that can be used in calculations.
    All variable names are case-insensitive and stored in uppercase.
    """

    def __init__(self) -> None:
        """Initialize an empty ledger."""
        self._ledger: Dict[str, Any] = {}
        self._history: list[Dict[str, Any]] = []

    def set_variable(self, name: str, value: Any) -> Dict[str, Any]:
        """
        Set or update a variable in the ledger.

        Args:
            name: Variable name (will be converted to uppercase).
            value: Variable value (typically numeric).

        Returns:
            Dict with status and message.
        """
        normalized_name = name.upper().strip()

        if not normalized_name:
            return {
                "success": False,
                "message": "Variable name cannot be empty."
            }

        old_value = self._ledger.get(normalized_name)
        self._ledger[normalized_name] = value

        operation = {
            "timestamp": datetime.now().isoformat(),
            "operation": "set_variable",
            "variable": normalized_name,
            "old_value": old_value,
            "new_value": value
        }
        self._history.append(operation)

        action = "updated" if old_value is not None else "set"
        logger.info(f"Variable {normalized_name} {action} to {value}")

        return {
            "success": True,
            "message": f"{normalized_name} is {action} to {value}.",
            "variable": normalized_name,
            "value": value,
            "previous_value": old_value
        }

    def get_variable(self, name: str) -> Dict[str, Any]:
        """
        Retrieve a variable from the ledger.

        Args:
            name: Variable name (case-insensitive).

        Returns:
            Dict with the variable value or error message.
        """
        normalized_name = name.upper().strip()

        if normalized_name not in self._ledger:
            return {
                "success": False,
                "message": f"Variable {normalized_name} not found in ledger.",
                "variable": normalized_name,
                "value": None
            }

        value = self._ledger[normalized_name]
        logger.info(f"Retrieved variable {normalized_name}: {value}")

        return {
            "success": True,
            "message": f"{normalized_name} = {value}",
            "variable": normalized_name,
            "value": value
        }

    def get_all_variables(self) -> Dict[str, Any]:
        """
        Get all variables currently in the ledger.

        Returns:
            Dict containing all variables.
        """
        return {
            "success": True,
            "variables": self._ledger.copy(),
            "count": len(self._ledger)
        }

    def delete_variable(self, name: str) -> Dict[str, Any]:
        """
        Delete a variable from the ledger.

        Args:
            name: Variable name to delete.

        Returns:
            Dict with status and message.
        """
        normalized_name = name.upper().strip()

        if normalized_name not in self._ledger:
            return {
                "success": False,
                "message": f"Variable {normalized_name} not found."
            }

        value = self._ledger.pop(normalized_name)

        operation = {
            "timestamp": datetime.now().isoformat(),
            "operation": "delete_variable",
            "variable": normalized_name,
            "value": value
        }
        self._history.append(operation)

        logger.info(f"Deleted variable {normalized_name}")

        return {
            "success": True,
            "message": f"{normalized_name} has been deleted.",
            "variable": normalized_name,
            "deleted_value": value
        }

    def clear_ledger(self) -> Dict[str, Any]:
        """
        Clear all variables from the ledger.

        Returns:
            Dict with status and message.
        """
        count = len(self._ledger)
        self._ledger.clear()

        operation = {
            "timestamp": datetime.now().isoformat(),
            "operation": "clear_ledger",
            "variables_cleared": count
        }
        self._history.append(operation)

        logger.info(f"Ledger cleared. {count} variables removed.")

        return {
            "success": True,
            "message": f"Ledger cleared. {count} variable(s) removed.",
            "cleared_count": count
        }

    def get_history(self) -> list[Dict[str, Any]]:
        """
        Get the history of all ledger operations.

        Returns:
            List of operation records.
        """
        return self._history.copy()

    def variable_exists(self, name: str) -> bool:
        """
        Check if a variable exists in the ledger.

        Args:
            name: Variable name to check.

        Returns:
            True if variable exists, False otherwise.
        """
        return name.upper().strip() in self._ledger
