# Quick Start Guide

Get the Voice Calculator Agent up and running in 5 minutes!

## Prerequisites

- Python 3.10+
- Gemini API key ([Get it here](https://makersuite.google.com/app/apikey))
- Deepgram API key ([Sign up here](https://console.deepgram.com/signup))

## Installation Steps

### 1. Set Up Environment

```bash
# Navigate to project directory
cd voice-calc-agent

# Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Keys

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your API keys
# GEMINI_API_KEY=your_key_here
# DEEPGRAM_API_KEY=your_key_here
```

### 4. Start the Server

```bash
python main.py
```

The server will start on `http://localhost:8000`

### 5. Open the Web Interface

Open your browser and go to:
```
http://localhost:8000
```

## Test the Acceptance Criteria

Try the following sequence to validate the system:

1. **Store a variable:**
   ```
   "I have one point five ounces of gold. Save that as My_Gold."
   ```
   Expected: "Got it. MY_GOLD is set to 1.5."

2. **Search for live data:**
   ```
   "What is the current price of gold per ounce in USD?"
   ```
   Expected: Current market price

3. **Calculate:**
   ```
   "Okay, calculate the total value of my gold in US dollars."
   ```
   Expected: MY_GOLD × price = total value

4. **Convert currency:**
   ```
   "Now, what's that in Euros?"
   ```
   Expected: USD value converted to EUR

5. **View audit trail:**
   ```
   "How did you get that?"
   ```
   Expected: Step-by-step breakdown

## Common Commands

- **Set Variable**: "Save 100 as my_budget"
- **Get Variable**: "What is my_budget?"
- **Calculate**: "Calculate my_budget times 1.5"
- **Search**: "What's the current EUR to USD rate?"
- **Audit**: "Show me how you calculated that"
- **Clear**: "Clear everything"

## API Testing

Test the API directly:

```bash
# Send a message
curl -X POST http://localhost:8000/api/message \
  -H "Content-Type: application/json" \
  -d '{"message": "Save 42 as test_value"}'

# Get ledger state
curl http://localhost:8000/api/ledger

# Get audit trail
curl http://localhost:8000/api/audit
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src
```

## Troubleshooting

**Problem**: Module not found errors
**Solution**: Make sure virtual environment is activated and dependencies are installed

**Problem**: API key errors
**Solution**: Check .env file has correct keys without quotes

**Problem**: Voice input not working
**Solution**: Use Chrome/Edge browser and grant microphone permissions

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore the API docs at `http://localhost:8000/api/docs`
- Check out the test files in `tests/` for usage examples
- Customize the system by modifying the agent prompts

## Project Structure Overview

```
voice-calc-agent/
├── src/
│   ├── agent/          # Gemini agent core
│   ├── tools/          # LedgerManager, Calculator, WebSearcher, AuditTrail
│   ├── services/       # Deepgram transcription
│   ├── api/            # FastAPI routes and models
│   └── web/            # Frontend UI
├── tests/              # Unit tests
├── main.py             # Entry point
└── README.md           # Full documentation
```

## Support

- Check logs in the console for detailed error messages
- Review the [README.md](README.md) troubleshooting section
- Ensure all API keys are valid and have sufficient credits

---

Happy calculating! 🎙️🧮
