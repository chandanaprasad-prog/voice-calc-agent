"""PythonCodeInterpreter tool for executing mathematical calculations safely."""

import ast
import operator
import math
from typing import Any, Dict
from datetime import datetime

from src.logger import setup_logger

logger = setup_logger(__name__)


class PythonCodeInterpreter:
    """
    Safely executes Python code for mathematical calculations.

    Uses a restricted execution environment to prevent security issues.
    Only allows mathematical operations and built-in functions.
    """

    # Allowed operators for safe execution
    ALLOWED_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    # Allowed built-in functions
    ALLOWED_BUILTINS = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
        "int": int,
        "float": float,
    }

    # Allowed math module functions
    ALLOWED_MATH = {
        "sqrt": math.sqrt,
        "ceil": math.ceil,
        "floor": math.floor,
        "pi": math.pi,
        "e": math.e,
    }

    def __init__(self) -> None:
        """Initialize the interpreter with execution history."""
        self._execution_history: list[Dict[str, Any]] = []

    def execute(self, code: str, variables: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute Python code safely with optional variables.

        Args:
            code: Python expression to evaluate.
            variables: Optional dict of variables to make available during execution.

        Returns:
            Dict with execution result and metadata.
        """
        if variables is None:
            variables = {}

        logger.info(f"Executing code: {code}")
        logger.debug(f"Available variables: {variables}")

        try:
            # Parse the code to AST
            parsed = ast.parse(code, mode='eval')

            # Validate the AST for safety
            self._validate_ast(parsed.body)

            # Create safe namespace
            safe_namespace = {
                **self.ALLOWED_BUILTINS,
                **self.ALLOWED_MATH,
                **variables
            }

            # Execute the code
            result = eval(compile(parsed, '<string>', 'eval'), {"__builtins__": {}}, safe_namespace)

            # Record execution
            execution_record = {
                "timestamp": datetime.now().isoformat(),
                "code": code,
                "variables": variables,
                "result": result,
                "success": True
            }
            self._execution_history.append(execution_record)

            logger.info(f"Execution successful. Result: {result}")

            return {
                "success": True,
                "result": result,
                "code": code,
                "variables_used": list(variables.keys())
            }

        except SyntaxError as e:
            error_msg = f"Syntax error in code: {str(e)}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "error_type": "SyntaxError",
                "code": code
            }

        except ValueError as e:
            error_msg = f"Invalid operation: {str(e)}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "error_type": "ValueError",
                "code": code
            }

        except ZeroDivisionError:
            error_msg = "Division by zero"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "error_type": "ZeroDivisionError",
                "code": code
            }

        except Exception as e:
            error_msg = f"Execution error: {str(e)}"
            logger.error(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "error_type": type(e).__name__,
                "code": code
            }

    def _validate_ast(self, node: ast.AST) -> None:
        """
        Validate that the AST only contains allowed operations.

        Args:
            node: AST node to validate.

        Raises:
            ValueError: If the AST contains disallowed operations.
        """
        if isinstance(node, ast.Num):  # Number literal
            return
        elif isinstance(node, ast.Name):  # Variable name
            return
        elif isinstance(node, ast.BinOp):  # Binary operation
            if type(node.op) not in self.ALLOWED_OPERATORS:
                raise ValueError(f"Operation {type(node.op).__name__} not allowed")
            self._validate_ast(node.left)
            self._validate_ast(node.right)
        elif isinstance(node, ast.UnaryOp):  # Unary operation
            if type(node.op) not in self.ALLOWED_OPERATORS:
                raise ValueError(f"Operation {type(node.op).__name__} not allowed")
            self._validate_ast(node.operand)
        elif isinstance(node, ast.Call):  # Function call
            if isinstance(node.func, ast.Name):
                if node.func.id not in {**self.ALLOWED_BUILTINS, **self.ALLOWED_MATH}:
                    raise ValueError(f"Function {node.func.id} not allowed")
            else:
                raise ValueError("Only simple function calls are allowed")
            for arg in node.args:
                self._validate_ast(arg)
        elif isinstance(node, ast.Constant):  # Python 3.8+ constant
            return
        else:
            raise ValueError(f"AST node type {type(node).__name__} not allowed")

    def get_execution_history(self) -> list[Dict[str, Any]]:
        """
        Get the history of all code executions.

        Returns:
            List of execution records.
        """
        return self._execution_history.copy()

    def clear_history(self) -> None:
        """Clear the execution history."""
        self._execution_history.clear()
        logger.info("Execution history cleared")
