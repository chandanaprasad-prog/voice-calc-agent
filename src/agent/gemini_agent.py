"""Gemini-powered agent core for orchestrating tools and managing conversations."""

from typing import Any, Dict, List, Optional
import json

import google.generativeai as genai
from google.generativeai.types import content_types
from google.ai.generativelanguage_v1beta.types import Type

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

        # List of models to try in order of preference
        # Prioritize models with better free tier limits (Dec 2025 quotas)
        # Source: https://www.aifreeapi.com/en/posts/gemini-api-free-quota
        model_fallbacks = [
            "models/gemini-2.5-flash-lite",  # 1000 RPD, best free tier
            "models/gemini-flash-lite-latest",  # Latest lite version
            "models/gemini-2.0-flash-lite-001",  # 2.0 lite version
            "models/gemini-2.0-flash",  # Standard 2.0 flash
            "models/gemini-flash-latest",  # Points to stable version
            "models/gemini-pro-latest",  # 100 RPD
            settings.gemini_model,  # User-configured model as fallback
        ]

        # Try to initialize model with fallback
        self.model = None
        last_error = None

        for model_name in model_fallbacks:
            try:
                logger.info(f"Attempting to initialize model: {model_name}")
                self.model = genai.GenerativeModel(
                    model_name=model_name,
                    tools=self._get_function_declarations()
                )
                logger.info(f"Successfully initialized model: {model_name}")
                break
            except Exception as e:
                last_error = e
                logger.warning(f"Failed to initialize {model_name}: {str(e)}")
                continue

        if self.model is None:
            raise RuntimeError(f"Failed to initialize any Gemini model. Last error: {last_error}")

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
                    "type": Type.OBJECT,
                    "properties": {
                        "name": {
                            "type": Type.STRING,
                            "description": "The name of the variable to set"
                        },
                        "value": {
                            "type": Type.NUMBER,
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
                    "type": Type.OBJECT,
                    "properties": {
                        "name": {
                            "type": Type.STRING,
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
                    "type": Type.OBJECT,
                    "properties": {
                        "expression": {
                            "type": Type.STRING,
                            "description": "Python expression to evaluate (e.g., 'MY_GOLD * 2420')"
                        },
                        "variables": {
                            "type": Type.OBJECT,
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
                    "type": Type.OBJECT,
                    "properties": {
                        "query": {
                            "type": Type.STRING,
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
                    "type": Type.OBJECT,
                    "properties": {}
                }
            },
            {
                "name": "clear_ledger",
                "description": "Clear all variables from the ledger",
                "parameters": {
                    "type": Type.OBJECT,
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
