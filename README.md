# Mortal Agent 🪦🧠

**A self-evolving AI agent with ephemeral execution - designed for minimal hardware.**

> *"The Body dies, but the Brain lives on."*

## The Philosophy

Standard AI agents run as continuous daemons, consuming RAM and CPU indefinitely. On an 8GB laptop, this is unsustainable. 

**Mortal Agent** uses a different architecture:

| Component | Type | Behavior |
|-----------|------|----------|
| **The Body** (agent.py) | Mortal | Ephemeral. Wakes up, thinks, acts, and dies in seconds. |
| **The Brain** (llama.cpp server) | Immortal | Runs in background, holding the AI model in VRAM/RAM. |

This keeps your RAM free for daily tasks while enabling instant wake states.

## Features

- 🪦 **Mortal Architecture** - Ephemeral execution frees resources between cycles
- 🧠 **Immortal Brain** - Persistent llama.cpp server for instant inference
- 💾 **Log-Structured Memory** - JSONL-based memory with `tail` and `grep` for efficiency
- 🔧 **ToolSmith** - Agent can create and register new tools
- 📋 **Project Management** - State machine for R&D initiatives
- ⚡ **NOP Optimization** - Only records meaningful actions
- 🤖 **Self-Evolving** - Agent grows its capabilities over time

## Installation

### From GitHub (Recommended)

```bash
pip install git+https://github.com/yourusername/mortal-agent.git
```

### From PyPI (Coming Soon)

```bash
pip install mortal-agent
```

### From Source

```bash
git clone https://github.com/yourusername/mortal-agent.git
cd mortal-agent
pip install -e .
```

## Quick Start

### 1. One-Line Setup with Model

```bash
# Initialize environment AND download the recommended model (Qwen3.5-9B ~4GB)
mortal-agent setup --download-model
```

This creates:
- `~/.mortal_agent/` - Base directory
- `~/.mortal_agent/models/` - Models directory
- `~/.mortal_agent/models/Qwen3.5-9B-UD-Q3_K_XL.gguf` - Optimized model for 8GB RAM
- `~/.mortal_agent/memory.jsonl` - Memory file
- `~/.mortal_agent/projects.json` - R&D projects
- `~/.mortal_agent/tool_registry.json` - Dynamic tools
- `~/.mortal_agent/config.yaml` - Configuration (auto-configured)

### 2. Alternative: Manual Setup

```bash
# Initialize environment only
mortal-agent setup

# Download model separately (~4GB, fits in 8GB RAM)
mortal-agent model download
```

### 3. Start the Brain

```bash
# Start the llama.cpp server (uses config.yaml model path)
mortal-agent brain start
```

Or with explicit model:

```bash
mortal-agent brain start --model ~/.mortal_agent/models/Qwen3.5-9B-UD-Q3_K_XL.gguf
```

For GPU support:

```bash
# Install llama-cpp-python with CUDA first
CMAKE_ARGS="-DGGML_CUDA=on" pip install llama-cpp-python[server]

mortal-agent brain start
```

### 4. Run the Agent

```bash
# Run a single wake cycle
mortal-agent run

# Run with a specific task
mortal-agent run --task "Check disk space and clean /tmp if over 80%"

# Check status
mortal-agent status
```

### 5. Schedule Automatic Wake Cycles

```bash
# Install cron job (wakes every 5 minutes by default)
mortal-agent cron install --interval 5

# Check cron logs
mortal-agent cron logs
```

## CLI Reference

```bash
mortal-agent --help

Commands:
  run          Run one wake cycle of the agent
  setup        Initialize the environment (use --download-model for full setup)
  status       Show current status
  chat         Start interactive chat session (infinite chat window)
  
  model        Manage AI models
    download   Download Qwen3.5-9B model (~4GB, optimized for 8GB RAM)
    list       List downloaded models
    remove     Remove a downloaded model
    
  memory       Manage agent memory
    show       Show recent memory entries
    search     Search memory for a keyword
    stats      Show memory statistics
    compact    Remove old memory entries
    
  project      Manage R&D projects
    list       List all projects
    create     Create a new project
    
  tool         Manage dynamic tools
    list       List all available tools
    create     Create a new tool template
    register   Register a tool from template
    
  brain        Manage the Immortal Brain
    start      Start the llama.cpp server
    check      Check if brain is running
    
  cron         Manage cron scheduling
    install    Install cron job
    uninstall  Remove cron job
    logs       Show cron logs
    
  chat        Start interactive chat session
```

## Remote Access (Chat from Another Machine)

You can control the agent remotely from your main desktop. This creates a rich, infinite chat window directly to the agent running on your laptop.

### Quick Setup

**On the Laptop (Agent Host):**

```bash
# 1. Run the remote access setup script
~/mortal-agent/scripts/setup_remote_access.sh

# 2. Start the Brain in background
mortal-agent brain start &

# 3. Or use tmux for persistence
~/.mortal_agent/start_brain_tmux.sh
~/.mortal_agent/start_chat_tmux.sh
```

**From Your Desktop:**

```bash
# Option A: Direct SSH into chat
ssh user@laptop-ip -t "mortal-agent chat"

# Option B: Attach to persistent tmux session
ssh user@laptop-ip -t "tmux attach -t mortal-chat"

# Option C: Port forward Brain, run chat locally
ssh -L 8000:127.0.0.1:8000 user@laptop-ip -N &
mortal-agent chat  # Now connects through tunnel
```

### Chat Interface Features

The `mortal-agent chat` command provides an interactive infinite chat window:

```
╔════════════════════════════════════════════════════════════╗
║              MORTAL AGENT - Interactive Chat                ║
╚════════════════════════════════════════════════════════════╝

Brain: http://127.0.0.1:8000/v1
History: ~/.mortal_agent/chat_history.txt
Type '/help' for commands, '/quit' to exit

You: What's the system status?

Thinking...

[Tool: execute_bash]
Args: {"cmd": "uptime && free -h"}
Result: load average: 0.15, 0.10, 0.05 Mem: 7.7G...

Agent: Your system is running smoothly! Load average is very low (0.15),
and you have 5.2GB RAM available out of 7.7GB total.
```

### Chat Commands

| Command | Description |
|---------|-------------|
| `/help` | Show available commands |
| `/quit` | Exit chat session |
| `/clear` | Clear conversation history |
| `/history` | View full chat history |
| `/save` | Export chat to file |
| `/status` | Check Brain connection |
| `/tools` | List available tools |
| `/memory` | Show recent memory |
| `/projects` | Show active projects |

### Persistent Chat with tmux

For long-running sessions that survive disconnection:

```bash
# On laptop - start chat in tmux
tmux new -s mortal-chat -x 200 -y 5000
mortal-agent chat

# Detach: Ctrl+B then D
# Reattach later:
tmux attach -t mortal-chat
```

### Network Architecture

```
┌─────────────────────┐         SSH          ┌─────────────────────┐
│   MAIN DESKTOP      │ ──────────────────►  │   LAPTOP (Agent)    │
│                     │                      │                     │
│  Terminal / Chat    │     Port Forward     │  ┌───────────────┐  │
│  ────────────────   │ ◄─────────────────►  │  │ BRAIN (8000)  │  │
│                     │                      │  └───────┬───────┘  │
│                     │                      │          │          │
│                     │                      │  ┌───────▼───────┐  │
│                     │                      │  │ CHAT SESSION  │  │
│                     │                      │  └───────────────┘  │
└─────────────────────┘                      └─────────────────────┘
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     CRON (Wake Scheduler)                    │
│                    */5 * * * * mortal-agent run              │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    MORTAL BODY (agent.py)                    │
│                         [Ephemeral]                          │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ 1. Load recent memory (tail -n 5 memory.jsonl)        │  │
│  │ 2. Load active projects                                │  │
│  │ 3. Query Brain via OpenAI API                         │  │
│  │ 4. Execute tool calls                                  │  │
│  │ 5. Write memory if action taken                       │  │
│  │ 6. Exit (die)                                         │  │
│  └───────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────┘
                             │ HTTP
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                  IMMORTAL BRAIN (llama.cpp)                  │
│                        [Persistent]                          │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ - Holds model in VRAM/RAM                              │  │
│  │ - OpenAI-compatible API on port 8000                  │  │
│  │ - Instant inference (no loading time)                 │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Memory System (The "Hippocampus")

The agent uses a Log-Structured memory system with JSONL files:

### Short-Term Memory (Wake State)
- Uses `tail` command to read last N entries
- Injected into system prompt for context
- Memory efficient - only loads what's needed

### Deep Memory (Search)
- Uses `grep` for full-text search
- Triggered manually by the agent
- Fast for text files, no vector DB overhead

### NOP Optimization
The agent tracks `action_taken` flag:
- If tools used → `action_taken = True` → Write to memory
- If no action → `action_taken = False` → No write (NOP)

Result: Memory contains only meaningful events.

## ToolSmith & Project Lifecycle

The agent can create its own tools:

```
┌──────────────────────────────────────────────────────┐
│              TOOLSMITH STATE MACHINE                  │
├──────────────────────────────────────────────────────┤
│                                                       │
│  1. Gap Analysis → Agent identifies missing capability│
│           │                                           │
│           ▼                                           │
│  2. RESEARCHING → web_search for docs/solutions      │
│           │                                           │
│           ▼                                           │
│  3. CODING → Write Python tool code                  │
│           │                                           │
│           ▼                                           │
│  4. TESTING → Test the tool                          │
│           │                                           │
│           ▼                                           │
│  5. COMPLETED → register_tool()                      │
│           │                                           │
│           ▼                                           │
│  6. Evolution → Tool available in future cycles      │
│                                                       │
└──────────────────────────────────────────────────────┘
```

## Configuration

### Environment Variables

All settings can be overridden with environment variables (prefix `MORTAL_`):

```bash
export MORTAL_BRAIN_HOST="127.0.0.1"
export MORTAL_BRAIN_PORT="8000"
export MORTAL_MODEL_PATH="/path/to/model.gguf"
export MORTAL_BASE_DIR="~/.mortal_agent"
export MORTAL_LOG_LEVEL="INFO"
```

### Configuration File

`~/.mortal_agent/config.yaml`:

```yaml
brain:
  host: "127.0.0.1"
  port: 8000
  model_path: "/path/to/model.gguf"
  context_size: 4096
  n_gpu_layers: -1  # -1 for all layers
  api_key: "not-needed"
  timeout: 120

memory:
  file_path: ""  # Auto-set to base_dir/memory.jsonl
  short_term_limit: 5
  max_search_results: 5
  max_entry_size: 2000

agent:
  max_internal_loops: 4
  wake_interval_minutes: 5
  log_level: "INFO"
  tools_dir: ""  # Auto-set to base_dir/tools

base_dir: "~/.mortal_agent"
```

## Deployment on Dedicated Laptop

### Hardware Requirements

- **RAM**: 8GB minimum (tested on HP Pavilion g6)
- **CPU**: Any modern x86_64 processor
- **GPU**: Optional (CUDA support for faster inference)
- **Storage**: ~10GB for model + agent data

### Systemd Service (Alternative to Cron)

Create `/etc/systemd/system/mortal-brain.service`:

```ini
[Unit]
Description=Mortal Agent Brain (llama.cpp server)
After=network.target

[Service]
Type=simple
User=youruser
ExecStart=/usr/bin/python3 -m llama_cpp.server --model /path/to/model.gguf --host 127.0.0.1 --port 8000 --n_ctx 4096
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/mortal-agent.timer`:

```ini
[Unit]
Description=Mortal Agent Wake Timer

[Timer]
OnCalendar=*:0/5
Persistent=true

[Install]
WantedBy=timers.target
```

Create `/etc/systemd/system/mortal-agent.service`:

```ini
[Unit]
Description=Mortal Agent Wake Cycle
After=mortal-brain.service

[Service]
Type=oneshot
User=youruser
ExecStart=/usr/local/bin/mortal-agent run

[Install]
WantedBy=multi-user.target
```

Enable services:

```bash
sudo systemctl daemon-reload
sudo systemctl enable mortal-brain.service
sudo systemctl start mortal-brain.service
sudo systemctl enable mortal-agent.timer
sudo systemctl start mortal-agent.timer
```

## Example Sessions

### Routine Heartbeat Check

```bash
$ mortal-agent run

[2024-01-15 14:00:00] Agent Waking...
[2024-01-15 14:00:05] NOP - No action taken. Going to sleep.
```

### Task Execution

```bash
$ mortal-agent run --task "Check disk space and report"

[2024-01-15 14:05:00] Agent Waking...
[Action] Bash: df -h /
[2024-01-15 14:05:03] Memory Updated. Sleeping.

==================================================
Agent Summary: Disk usage is at 45% (47GB used of 105GB).
Root partition has adequate free space.
==================================================
```

### Self-Improvement

```bash
$ mortal-agent run --task "I need to track Bitcoin prices"

[2024-01-15 14:10:00] Agent Waking...
[Action] create_project: goal="Track Bitcoin prices"
[2024-01-15 14:10:02] Project created: proj_1705319400

# Next wake cycle...
[2024-01-15 14:15:00] Agent Waking...
[Action] web_search: "bitcoin price API python"
[Action] update_project: RESEARCHING -> CODING
[Action] execute_bash: cat > ~/.mortal_agent/tools/bitcoin_price.py << 'EOF'
...

# Later...
[Action] register_tool: bitcoin_price
[2024-01-15 14:30:00] Tool 'bitcoin_price' registered successfully!
```

## API Reference

### Python API

```python
from mortal_agent import MortalAgent
from mortal_agent.utils.config import load_config

# Load configuration
config = load_config()

# Create agent
agent = MortalAgent(config=config)

# Run wake cycle
result = agent.run(task="Your task here")

# Get status
status = agent.get_status()
```

### Custom Tool Implementation

```python
# ~/.mortal_agent/tools/my_tool.py

def execute(**kwargs) -> str:
    """
    Execute the my_tool tool.
    
    Args:
        param1: Description of param1
    
    Returns:
        Result string
    """
    # Your implementation
    return "Result"

SCHEMA = {
    "type": "object",
    "properties": {
        "param1": {
            "type": "string",
            "description": "Description"
        }
    },
    "required": ["param1"]
}
```

Register:
```bash
mortal-agent tool register my_tool --description "Does something useful"
```

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

- [llama.cpp](https://github.com/ggerganov/llama.cpp) - Efficient LLM inference
- [OpenAI API](https://openai.com/api/) - API compatibility
- The philosophy of ephemeral computing

---

*"In the dance of mortality, the agent lives briefly but learns eternally."*
