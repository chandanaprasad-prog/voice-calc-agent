"""LangChain tool adapters for existing tool implementations."""

from typing import List, Dict, Any, Optional
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.tools.ledger_manager import LedgerManager
from src.tools.python_interpreter import PythonCodeInterpreter
from src.tools.web_searcher import WebSearcher
from src.tools.audit_trail import AuditTrail


# Pydantic schemas for tool inputs
class SetVariableInput(BaseModel):
    """Input for set_variable tool."""
    name: str = Field(description="Variable name to set")
    value: float = Field(description="Numeric value to assign")


class GetVariableInput(BaseModel):
    """Input for get_variable tool."""
    name: str = Field(description="Variable name to retrieve")


class CalculateInput(BaseModel):
    """Input for calculate tool."""
    expression: str = Field(description="Python expression to evaluate (e.g., 'MY_GOLD * 2420')")
    variables: Dict[str, float] = Field(
        default_factory=dict,
        description="Dictionary of variable names and values to use in calculation"
    )


class WebSearchInput(BaseModel):
    """Input for web_search tool."""
    query: str = Field(description="Search query (e.g., 'current gold price per ounce USD')")


class EmptyInput(BaseModel):
    """Empty input schema for tools that take no arguments."""
    pass


def create_langchain_tools(
    ledger: LedgerManager,
    interpreter: PythonCodeInterpreter,
    searcher: WebSearcher,
    audit: AuditTrail
) -> List[StructuredTool]:
    """
    Create LangChain-compatible tools from existing implementations.

    Args:
        ledger: LedgerManager instance for variable storage
        interpreter: PythonCodeInterpreter instance for calculations
        searcher: WebSearcher instance for web searches
        audit: AuditTrail instance for operation tracking

    Returns:
        List of LangChain StructuredTool instances
    """

    # Wrapper functions that call existing tool implementations
    def set_variable_wrapper(name: str, value: float) -> dict:
        """Set or update a variable in the ledger."""
        result = ledger.set_variable(name, value)
        audit.record_operation(
            "variable_set",
            f"Set {name} = {value}",
            details={"name": name, "value": value},
            result=result
        )
        return result

    def get_variable_wrapper(name: str) -> dict:
        """Retrieve a variable value from the ledger."""
        return ledger.get_variable(name)

    def calculate_wrapper(expression: str, variables: Optional[Dict[str, float]] = None) -> dict:
        """Perform a mathematical calculation using Python."""
        if not variables:
            variables = ledger.get_all_variables()["variables"]
        result = interpreter.execute(expression, variables)
        audit.record_operation(
            "calculation",
            f"Calculated: {expression}",
            details={"expression": expression, "variables": variables},
            result=result.get("result")
        )
        return result

    def web_search_wrapper(query: str) -> dict:
        """Search the web for real-time information."""
        result = searcher.search(query)
        audit.record_operation(
            "search",
            f"Searched: {query}",
            details={"query": query},
            result=result
        )
        return result

    def get_audit_trail_wrapper() -> dict:
        """Get the audit trail showing how the last calculation was performed."""
        return audit.get_last_calculation_trace()

    def clear_ledger_wrapper() -> dict:
        """Clear all variables from the ledger."""
        result = ledger.clear_ledger()
        audit.record_operation(
            "ledger_clear",
            "Cleared all variables",
            result=result
        )
        return result

    # Create LangChain StructuredTool instances
    return [
        StructuredTool(
            name="set_variable",
            description="Set or update a variable in the ledger with a name and numeric value",
            func=set_variable_wrapper,
            args_schema=SetVariableInput,
        ),
        StructuredTool(
            name="get_variable",
            description="Retrieve the value of a variable from the ledger by name",
            func=get_variable_wrapper,
            args_schema=GetVariableInput,
        ),
        StructuredTool(
            name="calculate",
            description="Perform a mathematical calculation using Python. Variables from the ledger can be referenced in the expression.",
            func=calculate_wrapper,
            args_schema=CalculateInput,
        ),
        StructuredTool(
            name="web_search",
            description=(
                "REQUIRED for current/real-time data. Use this tool when the user asks about: "
                "current prices (gold, silver, stocks, crypto), exchange rates (USD/INR, EUR/USD), "
                "today's rates, latest prices, or any time-sensitive information. "
                "ALWAYS use this tool instead of relying on training data for price/rate queries."
            ),
            func=web_search_wrapper,
            args_schema=WebSearchInput,
        ),
        StructuredTool(
            name="get_audit_trail",
            description="Get the audit trail showing step-by-step breakdown of how the last calculation was performed",
            func=get_audit_trail_wrapper,
            args_schema=EmptyInput,
        ),
        StructuredTool(
            name="clear_ledger",
            description="Clear all variables from the ledger",
            func=clear_ledger_wrapper,
            args_schema=EmptyInput,
        ),
    ]
