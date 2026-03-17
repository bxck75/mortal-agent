# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-01-15

### Added
- Initial release of Mortal Agent
- Mortal Architecture: Ephemeral agent body with persistent brain
- Log-Structured Memory System using JSONL
  - Short-term memory via `tail` command
  - Deep memory search via `grep`
  - NOP optimization to prevent memory bloat
- ToolSmith capability for self-improvement
  - Project management with state machine
  - Dynamic tool creation and registration
  - Research → Code → Test → Deploy workflow
- OpenAI-compatible API integration with llama.cpp
- Comprehensive CLI with commands:
  - `run`: Execute wake cycle
  - `setup`: Initialize environment
  - `status`: Show agent status
  - `memory`: Manage memory (show, search, stats, compact)
  - `project`: Manage R&D projects (list, create)
  - `tool`: Manage dynamic tools (list, create, register)
  - `brain`: Manage llama.cpp server (start, check)
  - `cron`: Manage cron scheduling (install, uninstall, logs)
- Configuration management
  - YAML config file support
  - Environment variable overrides
  - .env file support
- Systemd service files for production deployment
- Comprehensive documentation and examples

### Core Features
- **Mortal Execution**: Agent wakes, acts, and dies in seconds
- **Memory Efficiency**: Uses system tools (tail, grep) for minimal overhead
- **Self-Evolution**: Agent can create new tools as needed
- **Resource Conscious**: Designed for 8GB RAM systems
- **Instant Wake**: No model loading time (Brain holds model)

### Technical Details
- Python 3.8+ support
- Type hints throughout
- Modular architecture
- OpenAI SDK compatibility
- Click-based CLI

## [Unreleased]

### Planned
- Web dashboard for monitoring
- Multi-agent coordination
- Enhanced tool templates
- Memory summarization
- Performance metrics collection
