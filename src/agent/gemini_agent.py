"""Gemini-powered agent core for orchestrating tools and managing conversations."""

from typing import Any, Dict, List, Optional
import json

import google.generativeai as genai

from src.config import settings
from src.logger import setup_logger
from src.tools.ledger_manager import LedgerManager
from src.tools.python_interpreter import PythonCodeInterpreter
from src.tools.web_searcher import WebSearcher
from src.tools.audit_trail import AuditTrail

logger = setup_logger(__name__)


class GeminiAgent:
    """
    Central agent powered by Gemini API.

    Manages conversation, understands user intent, and orchestrates tools
    to perform calculations, manage variables, and retrieve external data.
    """

    def __init__(self) -> None:
        """Initialize the Gemini agent with all tools."""
        # Configure Gemini API
        genai.configure(api_key=settings.gemini_api_key)

        # Initialize tools
        self.ledger = LedgerManager()
        self.interpreter = PythonCodeInterpreter()
        self.searcher = WebSearcher()
        self.audit = AuditTrail()

        # Initialize model with function calling
        self.model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            tools=[self._get_function_declarations()]
        )

        # Conversation history
        self.chat = self.model.start_chat(history=[])

        logger.info("GeminiAgent initialized successfully")

    def _get_function_declarations(self) -> List[Dict[str, Any]]:
        """
        Define function declarations for Gemini function calling.

        Returns:
            List of function declarations.
        """
        return [
            {
                "name": "set_variable",
                "description": "Set or update a variable in the ledger with a name and value",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "The name of the variable to set"
                        },
                        "value": {
                            "type": "number",
                            "description": "The numeric value to assign to the variable"
                        }
                    },
                    "required": ["name", "value"]
                }
            },
            {
                "name": "get_variable",
                "description": "Retrieve the value of a variable from the ledger",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "The name of the variable to retrieve"
                        }
                    },
                    "required": ["name"]
                }
            },
            {
                "name": "calculate",
                "description": "Perform a mathematical calculation using Python. Variables from the ledger can be referenced.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "Python expression to evaluate (e.g., 'MY_GOLD * 2420')"
                        },
                        "variables": {
                            "type": "object",
                            "description": "Dictionary of variable names and values to use in the calculation"
                        }
                    },
                    "required": ["expression"]
                }
            },
            {
                "name": "web_search",
                "description": "Search the web for real-time information like prices, conversion rates, or current data",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query (e.g., 'current gold price per ounce USD')"
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "get_audit_trail",
                "description": "Get the audit trail showing how the last calculation was performed",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "clear_ledger",
                "description": "Clear all variables from the ledger",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        ]

    def process_message(self, user_message: str) -> str:
        """
        Process a user message and generate a response.

        Args:
            user_message: User's input message.

        Returns:
            Agent's response as a string.
        """
        logger.info(f"Processing message: {user_message}")

        try:
            # Send message to Gemini
            response = self.chat.send_message(user_message)

            # Check if function calls are needed
            if response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if fn := part.function_call:
                        # Execute the function call
                        result = self._execute_function(fn.name, dict(fn.args))

                        # Send function result back to model
                        response = self.chat.send_message(
                            genai.protos.Content(
                                parts=[genai.protos.Part(
                                    function_response=genai.protos.FunctionResponse(
                                        name=fn.name,
                                        response={"result": result}
                                    )
                                )]
                            )
                        )

            # Extract text response
            final_response = response.text
            logger.info(f"Generated response: {final_response}")

            return final_response

        except Exception as e:
            error_msg = f"Error processing message: {str(e)}"
            logger.error(error_msg)
            return f"I apologize, but I encountered an error: {str(e)}"

    def _execute_function(self, function_name: str, args: Dict[str, Any]) -> Any:
        """
        Execute a tool function based on the function call from Gemini.

        Args:
            function_name: Name of the function to execute.
            args: Arguments for the function.

        Returns:
            Result of the function execution.
        """
        logger.info(f"Executing function: {function_name} with args: {args}")

        try:
            if function_name == "set_variable":
                result = self.ledger.set_variable(args["name"], args["value"])
                self.audit.record_operation(
                    "variable_set",
                    f"Set {args['name']} = {args['value']}",
                    details=args,
                    result=result
                )
                return result

            elif function_name == "get_variable":
                result = self.ledger.get_variable(args["name"])
                return result

            elif function_name == "calculate":
                variables = args.get("variables", {})

                # Get all variables from ledger if not provided
                if not variables:
                    ledger_vars = self.ledger.get_all_variables()
                    variables = ledger_vars.get("variables", {})

                result = self.interpreter.execute(args["expression"], variables)
                self.audit.record_operation(
                    "calculation",
                    f"Calculated: {args['expression']}",
                    details={"expression": args["expression"], "variables": variables},
                    result=result.get("result")
                )
                return result

            elif function_name == "web_search":
                result = self.searcher.search(args["query"])
                self.audit.record_operation(
                    "search",
                    f"Searched: {args['query']}",
                    details=args,
                    result=result
                )
                return result

            elif function_name == "get_audit_trail":
                result = self.audit.get_last_calculation_trace()
                return result

            elif function_name == "clear_ledger":
                result = self.ledger.clear_ledger()
                self.audit.record_operation(
                    "ledger_clear",
                    "Cleared all variables",
                    result=result
                )
                return result

            else:
                return {"error": f"Unknown function: {function_name}"}

        except Exception as e:
            error_msg = f"Error executing {function_name}: {str(e)}"
            logger.error(error_msg)
            return {"error": error_msg}

    def get_ledger_state(self) -> Dict[str, Any]:
        """Get the current state of the ledger."""
        return self.ledger.get_all_variables()

    def reset_session(self) -> None:
        """Reset the agent session, clearing all history and state."""
        self.ledger.clear_ledger()
        self.interpreter.clear_history()
        self.searcher.clear_history()
        self.audit.clear_trail()
        self.chat = self.model.start_chat(history=[])
        logger.info("Session reset complete")
