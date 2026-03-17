"""
Mortal Agent - A self-evolving AI agent with ephemeral execution.

Philosophy: "Mortal" vs "Immortal"
- The Body (agent.py): Ephemeral. Wakes up, thinks, acts, and dies.
- The Brain (llama.cpp server): Immortal. Runs in background holding the AI model.

This keeps RAM free while enabling instant wake states.
"""

__version__ = "1.0.0"
__author__ = "Mortal Agent Contributors"
__license__ = "MIT"

from mortal_agent.core.agent import MortalAgent
from mortal_agent.core.memory import MemoryManager
from mortal_agent.core.projects import ProjectManager
from mortal_agent.core.tools import ToolRegistry

__all__ = [
    "MortalAgent",
    "MemoryManager", 
    "ProjectManager",
    "ToolRegistry",
]
