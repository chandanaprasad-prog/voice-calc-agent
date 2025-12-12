# Contributing to Voice Calculator Agent

Thank you for your interest in contributing to the Voice Calculator Agent project!

## Development Setup

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/your-username/voice-calc-agent.git
   cd voice-calc-agent
   ```
3. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
4. Install development dependencies:
   ```bash
   pip install pytest pytest-cov black isort flake8 mypy
   ```

## Code Style

This project follows these style guidelines:

- **PEP 8** for Python code style
- **Black** for code formatting (100 character line length)
- **isort** for import sorting
- **Type hints** for all function signatures
- **Docstrings** for all public functions and classes

### Running Code Formatters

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

## Testing

All new features must include tests.

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test
pytest tests/test_ledger_manager.py::test_set_variable
```

### Writing Tests

- Place test files in `tests/` directory
- Name test files as `test_*.py`
- Name test functions as `test_*`
- Use descriptive test names
- Follow AAA pattern: Arrange, Act, Assert

Example:
```python
def test_calculation_with_variables():
    """Test calculation with variables."""
    # Arrange
    interpreter = PythonCodeInterpreter()
    variables = {"x": 10, "y": 5}

    # Act
    result = interpreter.execute("x * y", variables)

    # Assert
    assert result["success"] is True
    assert result["result"] == 50
```

## Pull Request Process

1. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes and commit:
   ```bash
   git add .
   git commit -m "Add feature: description"
   ```

3. Ensure all tests pass:
   ```bash
   pytest
   ```

4. Format and lint your code:
   ```bash
   black src/ tests/
   isort src/ tests/
   flake8 src/ tests/
   ```

5. Push to your fork:
   ```bash
   git push origin feature/your-feature-name
   ```

6. Open a Pull Request with:
   - Clear description of changes
   - Reference to any related issues
   - Screenshots for UI changes
   - Test results

## Commit Message Guidelines

Follow conventional commits format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Example:
```
feat(web-search): Add support for currency conversion

Implement currency conversion detection in WebSearcher
to automatically extract exchange rates from search results.

Closes #42
```

## Adding New Features

### New Tools

To add a new tool:

1. Create tool file in `src/tools/`
2. Implement tool class with clear interface
3. Add function declaration in `gemini_agent.py`
4. Add function execution handler
5. Write comprehensive tests
6. Update documentation

### New API Endpoints

To add a new endpoint:

1. Define Pydantic models in `src/api/models.py`
2. Implement route in `src/api/routes.py`
3. Add tests for the endpoint
4. Update API documentation in README

## Documentation

- Update README.md for user-facing changes
- Add docstrings to all new functions/classes
- Update QUICKSTART.md if setup process changes
- Keep examples current with code changes

## Issue Reporting

When reporting issues, please include:

1. Clear description of the problem
2. Steps to reproduce
3. Expected vs actual behavior
4. System information (OS, Python version)
5. Relevant logs or error messages
6. Screenshots if applicable

## Code Review

All contributions will be reviewed for:

- Code quality and style
- Test coverage
- Documentation completeness
- Security considerations
- Performance implications

## Questions?

Feel free to open an issue for:
- Feature requests
- Bug reports
- Documentation improvements
- General questions

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

---

Thank you for contributing! 🎉
