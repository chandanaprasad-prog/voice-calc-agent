"""AuditTrail tool for tracking and reporting all operations."""

from typing import Any, Dict, List, Optional
from datetime import datetime

from src.logger import setup_logger

logger = setup_logger(__name__)


class AuditTrail:
    """
    Maintains a comprehensive audit trail of all system operations.

    Tracks calculations, variable operations, searches, and agent decisions.
    """

    def __init__(self) -> None:
        """Initialize an empty audit trail."""
        self._trail: List[Dict[str, Any]] = []

    def record_operation(
        self,
        operation_type: str,
        description: str,
        details: Optional[Dict[str, Any]] = None,
        result: Optional[Any] = None
    ) -> None:
        """
        Record an operation in the audit trail.

        Args:
            operation_type: Type of operation (e.g., 'calculation', 'variable_set', 'search').
            description: Human-readable description of the operation.
            details: Additional details about the operation.
            result: Result of the operation.
        """
        record = {
            "timestamp": datetime.now().isoformat(),
            "operation_type": operation_type,
            "description": description,
            "details": details or {},
            "result": result
        }

        self._trail.append(record)
        logger.debug(f"Recorded operation: {operation_type} - {description}")

    def get_trail(
        self,
        operation_type: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve the audit trail, optionally filtered.

        Args:
            operation_type: Filter by operation type (optional).
            limit: Maximum number of records to return (optional).

        Returns:
            List of audit trail records.
        """
        trail = self._trail

        if operation_type:
            trail = [r for r in trail if r["operation_type"] == operation_type]

        if limit:
            trail = trail[-limit:]

        return trail

    def get_last_calculation_trace(self) -> Dict[str, Any]:
        """
        Get a detailed trace of the last calculation.

        Returns a step-by-step breakdown of how the last calculation was performed.

        Returns:
            Dict containing the calculation trace.
        """
        # Find the last calculation operation
        calculation_ops = [
            r for r in self._trail
            if r["operation_type"] in ["calculation", "variable_set", "search"]
        ]

        if not calculation_ops:
            return {
                "success": False,
                "message": "No calculations found in history."
            }

        # Get operations related to the last calculation
        last_calc_index = len(self._trail) - 1
        for i in range(len(self._trail) - 1, -1, -1):
            if self._trail[i]["operation_type"] == "calculation":
                last_calc_index = i
                break

        # Collect all relevant operations
        relevant_ops = []
        for i in range(max(0, last_calc_index - 10), last_calc_index + 1):
            if i < len(self._trail):
                relevant_ops.append(self._trail[i])

        # Build the trace
        trace_steps = []
        for idx, op in enumerate(relevant_ops, 1):
            step = f"Step {idx}: {op['description']}"
            if op.get('result'):
                step += f" → Result: {op['result']}"
            trace_steps.append(step)

        return {
            "success": True,
            "calculation": relevant_ops[-1] if relevant_ops else None,
            "trace": trace_steps,
            "full_operations": relevant_ops
        }

    def get_formatted_trace(self) -> str:
        """
        Get a human-readable formatted trace of the last calculation.

        Returns:
            Formatted string describing the calculation steps.
        """
        trace_data = self.get_last_calculation_trace()

        if not trace_data["success"]:
            return trace_data["message"]

        formatted = "Here's how I calculated that:\n\n"
        for step in trace_data["trace"]:
            formatted += f"  {step}\n"

        return formatted

    def clear_trail(self) -> Dict[str, Any]:
        """
        Clear the entire audit trail.

        Returns:
            Dict with status and count of cleared records.
        """
        count = len(self._trail)
        self._trail.clear()
        logger.info(f"Audit trail cleared. {count} records removed.")

        return {
            "success": True,
            "message": f"Audit trail cleared. {count} record(s) removed.",
            "cleared_count": count
        }

    def get_summary(self) -> Dict[str, Any]:
        """
        Get a summary of all operations in the audit trail.

        Returns:
            Dict with operation counts and statistics.
        """
        operation_counts = {}
        for record in self._trail:
            op_type = record["operation_type"]
            operation_counts[op_type] = operation_counts.get(op_type, 0) + 1

        return {
            "total_operations": len(self._trail),
            "operation_counts": operation_counts,
            "first_operation": self._trail[0]["timestamp"] if self._trail else None,
            "last_operation": self._trail[-1]["timestamp"] if self._trail else None
        }

    def export_trail(self) -> List[Dict[str, Any]]:
        """
        Export the complete audit trail.

        Returns:
            Complete list of all audit trail records.
        """
        return self._trail.copy()
