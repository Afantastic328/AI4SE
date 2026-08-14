# Project Conventions

## Code Style
- Python 3.10+, use type hints everywhere
- Line length: 100 characters
- Use dataclasses for data structures
- Use Enum for finite states
- No comments unless explicitly requested

## Testing
- pytest for all tests
- Run: `pytest -v`
- All core mechanism tests must work with MockProvider (no network)
- TDD: write failing test → verify red → implement → verify green → refactor

## Directory Structure
- src/wise/: source code
- tests/: test files
- wise-rules.yaml: governance rules (editable by user)
- CONVENTIONS.md: this file

## Dependencies
- httpx for HTTP calls
- pyyaml for config
- keyring for credential storage
- gradio for web UI
- structlog for logging
- click for CLI

## Naming
- Files: snake_case.py
- Classes: PascalCase
- Functions/methods: snake_case
- Constants: UPPER_SNAKE_CASE
