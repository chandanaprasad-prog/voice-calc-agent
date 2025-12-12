# Voice Calculator Agent

A voice-native, agentic system that allows users to perform complex, stateful calculations through natural language. The system integrates real-time information from the web, maintains a ledger of variables, executes calculations with perfect accuracy, and provides transparent audit trails.

## Features

- **Voice Input**: Real-time speech-to-text transcription using Deepgram API
- **Natural Language Processing**: Powered by Google Gemini for understanding user intent
- **Variable Management**: Store and manage named variables in a session ledger
- **Accurate Calculations**: Python-based code interpreter ensures 100% mathematical accuracy
- **Live Data Retrieval**: Web search integration for real-time prices, conversion rates, and more
- **Audit Trails**: Complete transparency with step-by-step calculation breakdowns
- **Web Interface**: Modern, responsive UI with voice and text input
- **RESTful API**: FastAPI backend with comprehensive endpoints

## Architecture

```
┌─────────────┐
│   User      │
│ (Voice/Text)│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Deepgram   │──► Speech-to-Text
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Gemini    │──► Intent Understanding
│    Agent    │    & Tool Orchestration
└──────┬──────┘
       │
       ├─────► LedgerManager (Variable Storage)
       ├─────► PythonCodeInterpreter (Calculations)
       ├─────► WebSearcher (Live Data)
       └─────► AuditTrail (History Tracking)
```

## Requirements

- Python 3.10 or higher
- Gemini API key (Google AI Studio)
- Deepgram API key
- (Optional) Google Custom Search API credentials

## Installation

### 1. Clone or Navigate to the Repository

```bash
cd voice-calc-agent
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

Using pip:
```bash
pip install -r requirements.txt
```

Or using Poetry:
```bash
poetry install
```

### 4. Configure Environment Variables

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` with your API keys:
```env
# Required
GEMINI_API_KEY=your_gemini_api_key_here
DEEPGRAM_API_KEY=your_deepgram_api_key_here

# Optional
GOOGLE_API_KEY=your_google_api_key_here
GOOGLE_CSE_ID=your_custom_search_engine_id_here

# Server Configuration
HOST=0.0.0.0
PORT=8000
DEBUG=True
LOG_LEVEL=INFO
```

#### Getting API Keys

1. **Gemini API Key**:
   - Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Create a new API key

2. **Deepgram API Key**:
   - Sign up at [Deepgram](https://console.deepgram.com/signup)
   - Create a new API key in the console

3. **Google Custom Search** (Optional):
   - Visit [Google Cloud Console](https://console.cloud.google.com/)
   - Enable Custom Search API
   - Create credentials

## Usage

### Starting the Server

```bash
python main.py
```

The server will start on `http://localhost:8000`

### Web Interface

Open your browser and navigate to:
```
http://localhost:8000
```

The web interface provides:
- Text input field for typing commands
- Microphone button for voice input
- Conversation history display
- Variable ledger viewer
- Audit trail access
- Session management

### Example Interactions

**Setting Variables:**
```
User: "Save 1.5 as My_Gold"
Agent: "Got it. MY_GOLD is set to 1.5."
```

**Web Search:**
```
User: "What is the current price of gold per ounce in USD?"
Agent: "The current price of gold is approximately $2,420 per ounce."
```

**Calculations:**
```
User: "Calculate the total value of my gold"
Agent: "The total value of your gold is $3,630."
```

**Currency Conversion:**
```
User: "What's that in Euros?"
Agent: "Based on a conversion rate of 0.92, that is approximately €3,339.60."
```

**Audit Trail:**
```
User: "How did you get that?"
Agent: [Shows step-by-step breakdown of the calculation]
```

## API Documentation

Once the server is running, visit:
- **Swagger UI**: `http://localhost:8000/api/docs`
- **ReDoc**: `http://localhost:8000/api/redoc`

### Key Endpoints

#### POST `/api/message`
Send a text message to the agent.

**Request:**
```json
{
  "message": "Save 10 as my_value"
}
```

**Response:**
```json
{
  "response": "MY_VALUE is set to 10.",
  "ledger_state": {
    "success": true,
    "variables": {
      "MY_VALUE": 10
    },
    "count": 1
  }
}
```

#### GET `/api/ledger`
Get all variables in the current ledger.

**Response:**
```json
{
  "success": true,
  "variables": {
    "MY_GOLD": 1.5,
    "MY_VALUE": 10
  },
  "count": 2
}
```

#### GET `/api/audit`
Get the audit trail for the last calculation.

**Response:**
```json
{
  "success": true,
  "trace": [
    "Step 1: Set MY_GOLD = 1.5",
    "Step 2: Searched: current gold price USD",
    "Step 3: Calculated: MY_GOLD * 2420 → Result: 3630"
  ]
}
```

#### POST `/api/session/reset`
Reset the session and clear all data.

**Response:**
```json
{
  "success": true,
  "message": "Session reset successfully"
}
```

## Project Structure

```
voice-calc-agent/
├── src/
│   ├── agent/
│   │   ├── __init__.py
│   │   └── gemini_agent.py       # Core agent orchestration
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── ledger_manager.py     # Variable storage
│   │   ├── python_interpreter.py # Safe calculation engine
│   │   ├── web_searcher.py       # Live data retrieval
│   │   └── audit_trail.py        # History tracking
│   ├── services/
│   │   ├── __init__.py
│   │   └── transcription.py      # Deepgram integration
│   ├── api/
│   │   ├── __init__.py
│   │   ├── app.py                # FastAPI application
│   │   ├── routes.py             # API endpoints
│   │   └── models.py             # Pydantic models
│   ├── web/
│   │   ├── index.html            # Web UI
│   │   ├── style.css             # Styles
│   │   └── app.js                # Frontend logic
│   ├── config.py                 # Configuration management
│   ├── logger.py                 # Logging setup
│   └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── test_ledger_manager.py
│   └── test_python_interpreter.py
├── main.py                       # Application entry point
├── requirements.txt
├── pyproject.toml
├── pytest.ini
├── .env.example
├── .gitignore
└── README.md
```

## Testing

Run the test suite:

```bash
# Using pytest
pytest

# With coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_ledger_manager.py
```

## Development

### Code Style

The project uses:
- **Black** for code formatting
- **isort** for import sorting
- **flake8** for linting
- **mypy** for type checking

```bash
# Format code
black src/ tests/

# Sort imports
isort src/ tests/

# Lint
flake8 src/ tests/

# Type check
mypy src/
```

### Adding New Features

1. Create feature branch
2. Implement changes with tests
3. Ensure all tests pass
4. Format and lint code
5. Update documentation
6. Submit pull request

## Security Considerations

- **Code Execution**: The Python interpreter uses AST validation to prevent arbitrary code execution
- **API Keys**: Never commit API keys to version control
- **CORS**: Configure allowed origins appropriately for production
- **Input Validation**: All API inputs are validated using Pydantic models

## Troubleshooting

### Voice Input Not Working

- Ensure you're using a supported browser (Chrome, Edge)
- Grant microphone permissions when prompted
- Check browser console for errors

### Deepgram Connection Issues

- Verify your API key is correct
- Check your internet connection
- Ensure you have sufficient API credits

### Gemini API Errors

- Verify your API key is valid
- Check API rate limits
- Review request quotas in Google AI Studio

## Limitations (Version 1.0)

- Session data is not persisted across server restarts
- Web search provides basic data extraction (not complex parsing)
- Limited to basic mathematical operations (no advanced functions)
- Single user session (no multi-user support)

## Future Enhancements

- [ ] Multi-session persistence with database
- [ ] User authentication and profiles
- [ ] Advanced mathematical functions
- [ ] Export calculation history
- [ ] Voice output (Text-to-Speech)
- [ ] Mobile application
- [ ] Collaborative sessions

## License

This project is provided as-is for educational and development purposes.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review API documentation
3. Check application logs
4. Raise an issue on the project repository

## Acknowledgments

- **Google Gemini** for LLM capabilities
- **Deepgram** for speech recognition
- **FastAPI** for the web framework
- **LangChain** for agent orchestration patterns

---

**Version:** 1.0.0
**Last Updated:** December 2024
