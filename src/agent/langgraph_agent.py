"""LangGraph-based agent with OpenAI primary and Gemini fallback."""

from typing import TypedDict, Annotated, List, Dict, Any, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import settings
from src.logger import setup_logger
from src.tools.ledger_manager import LedgerManager
from src.tools.python_interpreter import PythonCodeInterpreter
from src.tools.web_searcher import WebSearcher
from src.tools.audit_trail import AuditTrail
from src.tools.langchain_adapters import create_langchain_tools

logger = setup_logger(__name__)


# System prompt for the agent
SYSTEM_PROMPT = """You are a voice calculator agent with access to web search and calculation tools.

WORKFLOW RULES:
1. When user saves a value (e.g., "save 20 as MY_GOLD"):
   - Use set_variable tool
   - Remember: variables are stored in the ledger

2. When user asks for current prices/rates:
   - Gold/silver prices → Use web_search tool ONCE
   - Stock prices → Use web_search tool ONCE
   - Exchange rates → Use web_search tool ONCE
   - Extract the price from search results
   - Remember the price for calculations

3. When user asks to calculate:
   - Check if you have all needed values (variables + prices from previous searches)
   - Use calculate tool with the expression
   - Example: If MY_GOLD=20 grams and gold price=₹13,390/gram, use calculate("20 * 13390")

4. CONTEXT AWARENESS:
   - Remember previous messages in the conversation
   - If user mentioned a price earlier, use it (don't search again)
   - If user saved a variable, use it in calculations
   - If user mentions a number after asking about worth, they're updating the quantity

IMPORTANT:
- Do NOT search for the same information multiple times
- After getting search results, use them for calculation
- Provide final answers, don't keep searching
- Use the ledger variables in your calculations"""


# State Definition
class AgentState(TypedDict):
    """Complete state for the voice calculator agent."""
    messages: Annotated[List[BaseMessage], add_messages]
    ledger: Dict[str, Any]
    audit_trail: List[Dict[str, Any]]
    llm_provider: str
    llm_failures: int
    last_error: str | None


class LangGraphAgent:
    """
    LangGraph-based agent with multi-LLM support.

    Uses OpenAI as primary LLM with Gemini as fallback.
    Maintains compatibility with existing API interface.
    """

    def __init__(self) -> None:
        """Initialize the LangGraph agent with all tools."""
        logger.info("Initializing LangGraphAgent...")

        # Initialize tools (existing implementation)
        self.ledger = LedgerManager()
        self.interpreter = PythonCodeInterpreter()
        self.searcher = WebSearcher()
        self.audit = AuditTrail()

        # Create LangChain tools
        self.tools = create_langchain_tools(
            self.ledger,
            self.interpreter,
            self.searcher,
            self.audit
        )

        # Conversation memory
        self.conversation_history: List[BaseMessage] = []

        # Build graph
        self.graph = self._build_graph()

        logger.info(f"LangGraphAgent initialized with primary LLM: {settings.primary_llm}")

    def _build_graph(self):
        """Construct the LangGraph workflow."""
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("initialize", self._initialize_state)
        workflow.add_node("llm_router", self._llm_router)
        workflow.add_node("openai_agent", self._openai_node)
        workflow.add_node("gemini_agent", self._gemini_node)
        workflow.add_node("tools", ToolNode(self.tools))

        # Define edges
        workflow.add_edge(START, "initialize")
        workflow.add_edge("initialize", "llm_router")

        # Route to appropriate LLM
        workflow.add_conditional_edges(
            "llm_router",
            lambda s: s["llm_provider"],
            {"openai": "openai_agent", "gemini": "gemini_agent"}
        )

        # Tool execution, retry with fallback, or end
        workflow.add_conditional_edges(
            "openai_agent",
            self._should_continue,
            {"tools": "tools", "retry": "llm_router", "end": END}
        )
        workflow.add_conditional_edges(
            "gemini_agent",
            self._should_continue,
            {"tools": "tools", "retry": "llm_router", "end": END}
        )

        # Tools loop back to router
        workflow.add_edge("tools", "llm_router")

        return workflow.compile()

    def _initialize_state(self, state: AgentState) -> AgentState:
        """Initialize state from tool instances."""
        logger.debug("Initializing state")
        return {
            **state,
            "ledger": self.ledger.get_all_variables()["variables"],
            "audit_trail": [],
            "llm_provider": settings.primary_llm,
            "llm_failures": 0,
            "last_error": None,
        }

    def _llm_router(self, state: AgentState) -> AgentState:
        """Route to appropriate LLM based on failures."""
        # If there's an error and fallback is enabled, switch to Gemini
        if (settings.enable_llm_fallback and
            state.get("last_error") and
            state.get("llm_failures", 0) > 0 and
            state["llm_provider"] == "openai"):
            logger.warning(f"⚠️ Switching to Gemini fallback due to OpenAI error: {state['last_error']}")
            return {**state, "llm_provider": "gemini", "last_error": None}

        # Also fallback if we hit the threshold
        if (settings.enable_llm_fallback and
            state["llm_failures"] >= settings.fallback_threshold):
            logger.warning(f"Falling back to Gemini after {state['llm_failures']} OpenAI failures")
            return {**state, "llm_provider": "gemini"}
        return state

    def _openai_node(self, state: AgentState) -> AgentState:
        """Process with OpenAI GPT-4."""
        logger.debug("Processing with OpenAI")
        try:
            llm = ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0,
            )
            llm_with_tools = llm.bind_tools(self.tools)

            # Add system message if not already present
            messages = state["messages"]
            if not any(isinstance(msg, SystemMessage) for msg in messages):
                messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

            response = llm_with_tools.invoke(messages)

            logger.debug("OpenAI response received successfully")
            return {
                **state,
                "messages": [response],
                "llm_failures": 0,
                "last_error": None,
            }
        except Exception as e:
            logger.error(f"OpenAI failed: {e}")
            return {
                **state,
                "llm_failures": state["llm_failures"] + 1,
                "last_error": str(e),
            }

    def _gemini_node(self, state: AgentState) -> AgentState:
        """Fallback to Gemini with model fallback list."""
        logger.debug("Processing with Gemini (fallback)")

        # List of valid Gemini models to try in order
        # Only use models that work with LangChain ChatGoogleGenerativeAI
        gemini_models = [
            "gemini-2.0-flash-exp",  # Experimental 2.0 (highest limits, most recommended)
            "models/gemini-2.0-flash-lite",  # 2.0 lite version
            "models/gemini-2.0-flash-thinking-exp-01-21",  # Thinking model
            "models/gemini-exp-1206",  # Experimental model
            settings.gemini_model,  # User configured model as last resort
        ]

        last_error = None

        for model_name in gemini_models:
            try:
                logger.info(f"🔄 Trying Gemini model: {model_name}")
                llm = ChatGoogleGenerativeAI(
                    model=model_name,
                    google_api_key=settings.gemini_api_key,
                )
                llm_with_tools = llm.bind_tools(self.tools)

                # Add system message if not already present
                messages = state["messages"]
                if not any(isinstance(msg, SystemMessage) for msg in messages):
                    messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

                response = llm_with_tools.invoke(messages)

                logger.info(f"✅ Gemini model {model_name} succeeded!")
                return {
                    **state,
                    "messages": [response],
                    "last_error": None,
                }
            except Exception as e:
                last_error = e
                logger.warning(f"❌ Gemini model {model_name} failed: {str(e)[:100]}")
                continue

        # All models failed
        logger.error(f"All Gemini models failed. Last error: {last_error}")
        return {
            **state,
            "last_error": f"Both LLMs failed: {last_error}",
        }

    def _should_continue(self, state: AgentState) -> Literal["tools", "end", "retry"]:
        """Decide if we need to execute tools or retry with fallback."""
        # Check if there was an error and we should retry with fallback
        if state.get("last_error") and state.get("llm_failures", 0) > 0:
            if settings.enable_llm_fallback and state["llm_provider"] == "openai":
                logger.warning(f"⚠️ OpenAI failed, will retry with Gemini fallback")
                return "retry"

        # Check if we have messages to process
        if not state["messages"]:
            logger.error("No messages in state")
            return "end"

        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            tool_names = [tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", "unknown")
                         for tc in last_message.tool_calls]
            logger.info(f"🔧 Calling tools: {tool_names}")
            return "tools"
        logger.info("✅ No tools needed, generating final answer")
        return "end"

    # Public API (maintains compatibility with existing API)
    def process_message(self, user_message: str) -> str:
        """
        Process user message (compatible with existing API).

        Args:
            user_message: User's input message.

        Returns:
            Agent's response as a string.
        """
        logger.info(f"Processing message: {user_message}")
        try:
            # Add user message to conversation history
            self.conversation_history.append(HumanMessage(content=user_message))

            # Invoke graph with full conversation history
            result = self.graph.invoke(
                {"messages": self.conversation_history},
                config={"recursion_limit": 50}  # Increase limit to handle complex queries
            )

            # Check if there was an error
            if result.get("last_error"):
                return f"I apologize, but I encountered an error: {result['last_error']}"

            # Debug: log all messages
            logger.debug(f"Total messages in result: {len(result['messages'])}")
            for i, msg in enumerate(result["messages"]):
                logger.debug(f"Message {i}: type={type(msg).__name__}, content_type={type(msg.content) if hasattr(msg, 'content') else 'N/A'}")

            # Extract final response - find the last AIMessage with content
            response_message = None
            for message in reversed(result["messages"]):
                if isinstance(message, AIMessage):
                    # Handle both string and list content
                    if isinstance(message.content, str) and message.content.strip():
                        response_message = message
                        response_text = message.content
                        break
                    elif isinstance(message.content, list) and len(message.content) > 0:
                        # Extract text from content blocks
                        text_parts = []
                        for block in message.content:
                            if isinstance(block, dict) and 'text' in block:
                                text_parts.append(block['text'])
                            elif isinstance(block, str):
                                text_parts.append(block)
                        if text_parts:
                            response_text = ' '.join(text_parts)
                            response_message = AIMessage(content=response_text)
                            break

            if response_message:
                # Update conversation history with all messages from result
                self.conversation_history = result["messages"]
                logger.info(f"Generated response: {response_text}")
                return response_text

            # Fallback: construct response from tool results if available
            from langchain_core.messages import ToolMessage
            for message in reversed(result["messages"]):
                if isinstance(message, ToolMessage):
                    # Extract the calculation result if it's a calculate tool
                    try:
                        if '"success": true' in str(message.content) and '"result"' in str(message.content):
                            import json
                            content_dict = json.loads(message.content) if isinstance(message.content, str) else message.content
                            if content_dict.get("success") and "result" in content_dict:
                                return f"The answer is {content_dict['result']}."
                    except:
                        pass

            return "I processed your request, but couldn't generate a response."

        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return f"I apologize, but I encountered an error: {str(e)}"

    def get_ledger_state(self) -> Dict[str, Any]:
        """Get current ledger state."""
        return self.ledger.get_all_variables()

    def reset_session(self) -> None:
        """Reset all session data."""
        self.ledger.clear_ledger()
        self.interpreter.clear_history()
        self.searcher.clear_history()
        self.audit.clear_trail()
        self.conversation_history = []
        logger.info("Session reset complete")
