# Contributing to CyberSeal6x Python SDK

Thank you for your interest in contributing! 🎉

## Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/cyberseal6x/python-sdk.git
   cd python-sdk
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install development dependencies**
   ```bash
   pip install -e ".[dev]"
   ```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=cyberseal6x --cov-report=html

# Run specific test
pytest tests/test_client.py -v
```

## Code Style

We use:
- **Black** for code formatting
- **Ruff** for linting
- **mypy** for type checking

Run before committing:
```bash
black cyberseal6x/
ruff check cyberseal6x/
mypy cyberseal6x/
```

## Commit Messages

Use conventional commits:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `test:` Test updates
- `chore:` Maintenance tasks

Example:
```
feat: add async batch scanning support
fix: handle network timeout errors correctly
docs: update README with new examples
```

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/amazing-feature`)
3. Make your changes
4. Run tests and linting
5. Commit with conventional commits
6. Push to your fork
7. Open a Pull Request

## Reporting Issues

Please include:
- Python version
- SDK version
- Minimal code to reproduce
- Error messages/stack traces

## Questions?

- Email: security@cyberseal6x.com
- GitHub Issues: https://github.com/cyberseal6x/python-sdk/issues

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
