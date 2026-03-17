"""
Memory System - The "Hippocampus" of the Mortal Agent.

Uses a Log-Structured memory system with .jsonl (JSON Lines) format.
This avoids heavy vector databases while maintaining efficient recall.

Two-tier memory:
- Short-Term Memory: Last N entries via `tail` command (instant context)
- Deep Memory: Full-text search via `grep` (triggered manually)
"""

import os
import json
import subprocess
import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class MemoryEntry:
    """A single memory entry."""
    timestamp: str
    summary: str
    action_taken: bool = True
    tools_used: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.tools_used is None:
            self.tools_used = []
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "summary": self.summary,
            "action_taken": self.action_taken,
            "tools_used": self.tools_used,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemoryEntry":
        return cls(
            timestamp=data.get("timestamp", ""),
            summary=data.get("summary", ""),
            action_taken=data.get("action_taken", True),
            tools_used=data.get("tools_used", []),
            metadata=data.get("metadata", {})
        )


class MemoryManager:
    """
    Manages the agent's memory using JSONL log-structured storage.
    
    Why JSONL?
    - Append-only writes are fast
    - Each line is a complete JSON object
    - Can use `tail` for recent entries (memory efficient)
    - Can use `grep` for searching (fast for text files)
    """
    
    def __init__(
        self,
        memory_file: str,
        short_term_limit: int = 5,
        max_search_results: int = 5,
        max_entry_size: int = 2000
    ):
        self.memory_file = memory_file
        self.short_term_limit = short_term_limit
        self.max_search_results = max_search_results
        self.max_entry_size = max_entry_size
        
        # Ensure memory file exists
        self._ensure_file()
    
    def _ensure_file(self):
        """Create memory file if it doesn't exist."""
        os.makedirs(os.path.dirname(self.memory_file), exist_ok=True)
        if not os.path.exists(self.memory_file):
            with open(self.memory_file, "w") as f:
                pass  # Create empty file
            logger.info(f"Created memory file: {self.memory_file}")
    
    def get_short_term_memory(self) -> str:
        """
        Get recent memory entries using `tail` command.
        This is memory-efficient - we only load what we need.
        
        Returns formatted string for injection into system prompt.
        """
        if not os.path.exists(self.memory_file) or os.path.getsize(self.memory_file) == 0:
            return "No previous memories."
        
        try:
            # Using 'tail' is memory efficient for old laptops
            result = subprocess.run(
                ["tail", "-n", str(self.short_term_limit), self.memory_file],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0 or not result.stdout.strip():
                return "No previous memories."
            
            # Parse and format entries
            lines = result.stdout.strip().split("\n")
            formatted_entries = []
            
            for line in lines:
                if line.strip():
                    try:
                        entry = json.loads(line)
                        timestamp = entry.get("timestamp", "?")
                        summary = entry.get("summary", "?")
                        action = entry.get("action_taken", True)
                        
                        # Indicate if this was an action or just observation
                        action_indicator = "✓" if action else "○"
                        formatted_entries.append(f"[{timestamp}] {action_indicator} {summary}")
                    except json.JSONDecodeError:
                        continue
            
            if not formatted_entries:
                return "No previous memories."
            
            return "\n".join(formatted_entries)
            
        except subprocess.TimeoutExpired:
            logger.error("Timeout reading memory file")
            return "Error: Memory read timeout."
        except Exception as e:
            logger.error(f"Error reading memory: {e}")
            return f"Error reading memory: {str(e)}"
    
    def get_recent_entries(self, n: int = None) -> List[MemoryEntry]:
        """
        Get recent memory entries as structured objects.
        
        Args:
            n: Number of entries to retrieve (default: short_term_limit)
        
        Returns:
            List of MemoryEntry objects
        """
        if n is None:
            n = self.short_term_limit
            
        if not os.path.exists(self.memory_file) or os.path.getsize(self.memory_file) == 0:
            return []
        
        try:
            result = subprocess.run(
                ["tail", "-n", str(n), self.memory_file],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                return []
            
            entries = []
            for line in result.stdout.strip().split("\n"):
                if line.strip():
                    try:
                        entries.append(MemoryEntry.from_dict(json.loads(line)))
                    except json.JSONDecodeError:
                        continue
            
            return entries
            
        except Exception as e:
            logger.error(f"Error getting recent entries: {e}")
            return []
    
    def search_deep_memory(self, keyword: str) -> str:
        """
        Deep search the entire memory file using `grep`.
        Triggered manually by the agent via search_memory tool.
        
        Args:
            keyword: Search term (case-insensitive)
        
        Returns:
            Formatted string with matching memories
        """
        if not os.path.exists(self.memory_file) or os.path.getsize(self.memory_file) == 0:
            return "Memory is empty."
        
        try:
            # Using grep for efficient text search
            result = subprocess.run(
                ["grep", "-i", keyword, self.memory_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return f"No memories found matching '{keyword}'."
            
            lines = result.stdout.strip().split("\n")[:self.max_search_results]
            formatted = []
            
            for line in lines:
                if line.strip():
                    try:
                        entry = json.loads(line)
                        timestamp = entry.get("timestamp", "?")
                        summary = entry.get("summary", "?")
                        formatted.append(f"[{timestamp}]: {summary}")
                    except json.JSONDecodeError:
                        continue
            
            if not formatted:
                return f"No memories found matching '{keyword}'."
            
            return "Found Deep Memories:\n" + "\n".join(formatted)
            
        except subprocess.TimeoutExpired:
            return "Error: Memory search timeout."
        except Exception as e:
            return f"Memory search error: {str(e)}"
    
    def append_memory(
        self,
        summary: str,
        action_taken: bool = True,
        tools_used: List[str] = None,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """
        Append a new memory entry.
        
        The "NOP" Optimization:
        - If action_taken is False, we don't write anything
        - This prevents memory filling up with useless "I checked the time" entries
        - Only meaningful events get recorded
        
        Args:
            summary: Human-readable summary of what happened
            action_taken: Whether the agent performed a meaningful action
            tools_used: List of tools used during this action
            metadata: Additional context data
        
        Returns:
            True if entry was written, False if skipped (NOP)
        """
        # NOP optimization: don't write if no action taken
        if not action_taken:
            logger.debug("NOP - No action taken, skipping memory write")
            return False
        
        # Truncate summary if too long (save tokens)
        if len(summary) > self.max_entry_size:
            summary = summary[:self.max_entry_size - 3] + "..."
        
        entry = MemoryEntry(
            timestamp=str(datetime.datetime.now()),
            summary=summary,
            action_taken=action_taken,
            tools_used=tools_used or [],
            metadata=metadata or {}
        )
        
        try:
            with open(self.memory_file, "a") as f:
                f.write(json.dumps(entry.to_dict()) + "\n")
            
            logger.info(f"Memory appended: {summary[:50]}...")
            return True
            
        except Exception as e:
            logger.error(f"Failed to append memory: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        if not os.path.exists(self.memory_file):
            return {"exists": False, "entries": 0, "size_bytes": 0}
        
        try:
            # Count lines (entries)
            result = subprocess.run(
                ["wc", "-l", self.memory_file],
                capture_output=True,
                text=True
            )
            
            line_count = int(result.stdout.split()[0]) if result.returncode == 0 else 0
            size_bytes = os.path.getsize(self.memory_file)
            
            return {
                "exists": True,
                "entries": line_count,
                "size_bytes": size_bytes,
                "size_human": self._human_readable_size(size_bytes),
                "file_path": self.memory_file
            }
        except Exception as e:
            return {"exists": True, "error": str(e)}
    
    @staticmethod
    def _human_readable_size(size: int) -> str:
        """Convert bytes to human readable format."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
    
    def compact_memory(self, keep_last: int = 100) -> Dict[str, Any]:
        """
        Compact memory file by keeping only recent entries.
        Use sparingly - this removes old memories.
        
        Args:
            keep_last: Number of recent entries to keep
        
        Returns:
            Statistics about the compaction
        """
        if not os.path.exists(self.memory_file):
            return {"success": False, "error": "Memory file doesn't exist"}
        
        try:
            # Read all entries
            with open(self.memory_file, "r") as f:
                lines = f.readlines()
            
            original_count = len(lines)
            
            if original_count <= keep_last:
                return {
                    "success": True,
                    "message": "No compaction needed",
                    "original_count": original_count,
                    "final_count": original_count
                }
            
            # Keep only last N entries
            kept_lines = lines[-keep_last:]
            
            # Write back
            with open(self.memory_file, "w") as f:
                f.writelines(kept_lines)
            
            return {
                "success": True,
                "original_count": original_count,
                "final_count": keep_last,
                "removed": original_count - keep_last
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
