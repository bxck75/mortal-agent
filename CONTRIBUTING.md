# Contributing to Mortal Agent

Thank you for your interest in contributing to Mortal Agent! This document provides guidelines and instructions for contributing.

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment. Please be considerate of others and follow standard open-source community guidelines.

## How to Contribute

### Reporting Bugs

If you find a bug, please open an issue with:

1. A clear title and description
2. Steps to reproduce the bug
3. Expected behavior
4. Actual behavior
5. Your environment (OS, Python version, hardware)
6. Any relevant logs or error messages

### Suggesting Features

Feature suggestions are welcome! Please open an issue with:

1. A clear title describing the feature
2. Use case: why would this feature be useful?
3. Possible implementation approach (if you have ideas)

### Pull Requests

1. **Fork the repository** and create your branch from `main`
2. **Make your changes** following the coding standards below
3. **Add tests** for new functionality
4. **Update documentation** if needed
5. **Run the test suite** to ensure nothing is broken
6. **Submit a pull request** with a clear description

## Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/mortal-agent.git
cd mortal-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run linting
black --check mortal_agent
isort --check mortal_agent
flake8 mortal_agent
mypy mortal_agent
```

## Coding Standards

### Python Style

- Follow PEP 8 guidelines
- Use Black for formatting (line length: 100)
- Use isort for import sorting
- Use type hints for all function signatures
- Write docstrings for all public functions and classes

### Code Organization

```
mortal_agent/
├── core/           # Core functionality (agent, memory, tools, projects)
├── cli/            # CLI commands
├── utils/          # Utilities (config, helpers)
└── tools/          # Dynamic tool templates
```

### Commit Messages

- Use clear, descriptive commit messages
- Start with a verb: Add, Fix, Update, Refactor, etc.
- Reference issues when applicable: "Fix memory leak (#123)"

Example:
```
Add memory compaction feature

- Implement compact_memory() method
- Add CLI command for memory compaction
- Update documentation
```

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=mortal_agent

# Run specific test file
pytest tests/test_memory.py

# Run specific test
pytest tests/test_memory.py::TestMemoryManager::test_append_memory
```

### Writing Tests

- Place tests in the `tests/` directory
- Name test files `test_*.py`
- Name test classes `Test*`
- Name test methods `test_*`
- Use fixtures for common setup

Example:
```python
class TestMyFeature:
    @pytest.fixture
    def setup_data(self):
        return {"key": "value"}
    
    def test_my_function(self, setup_data):
        result = my_function(setup_data)
        assert result is True
```

## Documentation

### Updating Documentation

- Update README.md for user-facing changes
- Update docstrings for API changes
- Add examples in `examples/` for new features
- Update CHANGELOG.md for all changes

### Docstring Format

Use Google-style docstrings:

```python
def my_function(param1: str, param2: int = 0) -> Dict[str, Any]:
    """
    Brief description of function.
    
    Longer description if needed, explaining the purpose
    and any important details.
    
    Args:
        param1: Description of param1.
        param2: Description of param2. Defaults to 0.
    
    Returns:
        Description of return value.
    
    Raises:
        ValueError: If param1 is empty.
    
    Example:
        >>> result = my_function("test", 5)
        >>> print(result["status"])
        "success"
    """
    pass
```

## Architecture Guidelines

### Mortal Philosophy

Keep in mind the core philosophy:

1. **Ephemeral Execution**: The agent should wake, act, and die quickly
2. **Resource Efficiency**: Optimize for limited hardware (8GB RAM)
3. **Use System Tools**: Prefer `tail`, `grep`, etc. over loading large data
4. **NOP Optimization**: Don't write to memory unless meaningful action taken

### Adding New Tools

When adding new core tools:

1. Add the tool schema to `ToolRegistry.CORE_TOOLS`
2. Implement the tool in `MortalAgent._dispatch_tool()`
3. Add tests for the tool
4. Update documentation

### Adding New CLI Commands

1. Add command function in `mortal_agent/cli/__init__.py`
2. Use Click decorators for options and arguments
3. Add help text
4. Add tests

## Release Process

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md
3. Create a git tag: `git tag v1.x.x`
4. Push tag: `git push origin v1.x.x`
5. GitHub Actions will build and publish to PyPI

## Getting Help

- Open a GitHub issue for questions
- Check existing issues before creating new ones
- Be patient - maintainers are volunteers

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Mortal Agent! 🪦🧠
