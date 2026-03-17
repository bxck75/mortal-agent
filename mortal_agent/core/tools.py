"""
Tool Registry - Dynamic Tool Management.

The agent can create and register new tools at runtime.
Tools are stored in tool_registry.json and loaded into
the agent's capabilities on each wake cycle.

Tool Lifecycle:
1. Agent identifies capability gap
2. Agent creates project (RESEARCHING)
3. Agent researches and designs tool
4. Agent writes Python code (CODING)
5. Agent registers tool in registry
6. Tool becomes available in future wake cycles
"""

import os
import json
import importlib.util
import sys
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@dataclass
class ToolSchema:
    """JSON Schema definition for a tool."""
    name: str
    description: str
    parameters: Dict[str, Any]
    
    def to_openai_format(self) -> Dict[str, Any]:
        """Convert to OpenAI function calling format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ToolSchema":
        func = data.get("function", {})
        return cls(
            name=func.get("name", ""),
            description=func.get("description", ""),
            parameters=func.get("parameters", {})
        )


class ToolRegistry:
    """
    Manages the dynamic tool registry.
    
    Tools are stored in tool_registry.json and can be:
    - Core tools (built-in, always available)
    - Dynamic tools (created by the agent)
    """
    
    # Core tools that are always available
    CORE_TOOLS = [
        {
            "type": "function",
            "function": {
                "name": "search_memory",
                "description": "Search deep memory history for past events and learnings",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                            "description": "Search term to find in memory"
                        }
                    },
                    "required": ["keyword"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "web_search",
                "description": "Search the web for information using DuckDuckGo",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query"
                        }
                    },
                    "required": ["query"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "create_project",
                "description": "Start a new R&D project to build a new tool or capability",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "goal": {
                            "type": "string",
                            "description": "What the project aims to achieve"
                        },
                        "reasoning": {
                            "type": "string",
                            "description": "Why this capability is needed"
                        },
                        "tool_name": {
                            "type": "string",
                            "description": "Suggested name for the resulting tool"
                        }
                    },
                    "required": ["goal", "reasoning"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "update_project",
                "description": "Update the status and notes of an R&D project",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "pid": {
                            "type": "string",
                            "description": "Project ID to update"
                        },
                        "status": {
                            "type": "string",
                            "enum": ["RESEARCHING", "CODING", "TESTING", "COMPLETED", "FAILED", "PAUSED"],
                            "description": "New status for the project"
                        },
                        "notes": {
                            "type": "string",
                            "description": "Notes to append to the project"
                        }
                    },
                    "required": ["pid", "status", "notes"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "register_tool",
                "description": "Register a newly created tool in the dynamic registry",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Name of the tool"
                        },
                        "desc": {
                            "type": "string",
                            "description": "Description of what the tool does"
                        },
                        "schema": {
                            "type": "object",
                            "description": "JSON Schema for tool parameters"
                        }
                    },
                    "required": ["name", "desc", "schema"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "execute_bash",
                "description": "Execute a bash command on the system. Use for file operations, running scripts, etc.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "cmd": {
                            "type": "string",
                            "description": "Bash command to execute"
                        }
                    },
                    "required": ["cmd"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "write_file",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Absolute path to the file"
                        },
                        "content": {
                            "type": "string",
                            "description": "Content to write to the file"
                        }
                    },
                    "required": ["path", "content"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read content from a file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Absolute path to the file"
                        }
                    },
                    "required": ["path"]
                }
            }
        }
    ]
    
    def __init__(self, registry_file: str, tools_dir: str):
        self.registry_file = registry_file
        self.tools_dir = tools_dir
        self._ensure_files()
        self._loaded_modules: Dict[str, Any] = {}
    
    def _ensure_files(self):
        """Create registry file and tools directory if needed."""
        os.makedirs(self.tools_dir, exist_ok=True)
        
        if not os.path.exists(self.registry_file):
            with open(self.registry_file, "w") as f:
                json.dump([], f)
            logger.info(f"Created tool registry: {self.registry_file}")
    
    def _load_registry(self) -> List[Dict[str, Any]]:
        """Load dynamic tools from registry file."""
        try:
            with open(self.registry_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def _save_registry(self, tools: List[Dict[str, Any]]):
        """Save tools to registry file."""
        with open(self.registry_file, "w") as f:
            json.dump(tools, f, indent=2)
    
    def get_all_tools(self) -> List[Dict[str, Any]]:
        """
        Get all available tools (core + dynamic).
        
        Returns:
            List of tools in OpenAI function calling format
        """
        core = self.CORE_TOOLS.copy()
        dynamic = self._load_registry()
        return core + dynamic
    
    def get_dynamic_tools(self) -> List[ToolSchema]:
        """Get only dynamic (agent-created) tools."""
        tools_data = self._load_registry()
        return [ToolSchema.from_dict(t) for t in tools_data]
    
    def register_tool(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        code_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Register a new dynamic tool.
        
        Args:
            name: Tool name (must be unique)
            description: What the tool does
            parameters: JSON Schema for parameters
            code_path: Path to the Python file implementing the tool
        
        Returns:
            Result dict with success status
        """
        # Validate parameters schema
        if not isinstance(parameters, dict):
            return {"success": False, "error": "Parameters must be a JSON Schema dict"}
        
        # Check for duplicate
        registry = self._load_registry()
        if any(t.get("function", {}).get("name") == name for t in registry):
            return {"success": False, "error": f"Tool '{name}' already exists"}
        
        # Create tool definition
        tool_def = {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        }
        
        # Add code path if provided
        if code_path:
            tool_def["_code_path"] = code_path
        
        registry.append(tool_def)
        self._save_registry(registry)
        
        logger.info(f"Registered tool: {name}")
        return {"success": True, "message": f"Tool '{name}' registered successfully"}
    
    def unregister_tool(self, name: str) -> Dict[str, Any]:
        """Remove a tool from the registry."""
        registry = self._load_registry()
        original_count = len(registry)
        
        registry = [t for t in registry if t.get("function", {}).get("name") != name]
        
        if len(registry) < original_count:
            self._save_registry(registry)
            logger.info(f"Unregistered tool: {name}")
            return {"success": True, "message": f"Tool '{name}' removed"}
        
        return {"success": False, "error": f"Tool '{name}' not found"}
    
    def load_tool_module(self, name: str) -> Optional[Callable]:
        """
        Load a dynamic tool's Python module.
        
        Args:
            name: Tool name
        
        Returns:
            Callable function or None if not found
        """
        if name in self._loaded_modules:
            return self._loaded_modules[name]
        
        registry = self._load_registry()
        
        for tool in registry:
            if tool.get("function", {}).get("name") == name:
                code_path = tool.get("_code_path")
                if code_path and os.path.exists(code_path):
                    try:
                        spec = importlib.util.spec_from_file_location(name, code_path)
                        if spec and spec.loader:
                            module = importlib.util.module_from_spec(spec)
                            sys.modules[name] = module
                            spec.loader.exec_module(module)
                            
                            # Look for execute function
                            if hasattr(module, "execute"):
                                self._loaded_modules[name] = module.execute
                                return module.execute
                        
                    except Exception as e:
                        logger.error(f"Failed to load tool module {name}: {e}")
        
        return None
    
    def get_tool_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get detailed info about a tool."""
        # Check core tools
        for tool in self.CORE_TOOLS:
            if tool.get("function", {}).get("name") == name:
                return {
                    "name": name,
                    "type": "core",
                    "definition": tool
                }
        
        # Check dynamic tools
        registry = self._load_registry()
        for tool in registry:
            if tool.get("function", {}).get("name") == name:
                return {
                    "name": name,
                    "type": "dynamic",
                    "definition": tool,
                    "code_path": tool.get("_code_path")
                }
        
        return None
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """List all tools with their types."""
        tools = []
        
        for tool in self.CORE_TOOLS:
            tools.append({
                "name": tool.get("function", {}).get("name", "unknown"),
                "type": "core",
                "description": tool.get("function", {}).get("description", "")
            })
        
        for tool in self._load_registry():
            tools.append({
                "name": tool.get("function", {}).get("name", "unknown"),
                "type": "dynamic",
                "description": tool.get("function", {}).get("description", "")
            })
        
        return tools
    
    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics."""
        dynamic = self._load_registry()
        
        return {
            "core_tools": len(self.CORE_TOOLS),
            "dynamic_tools": len(dynamic),
            "total": len(self.CORE_TOOLS) + len(dynamic),
            "tools_dir": self.tools_dir
        }


def create_tool_template(name: str, description: str) -> str:
    """
    Generate a Python template for a new tool.
    
    Args:
        name: Tool name
        description: Tool description
    
    Returns:
        Python code template string
    """
    return f'''"""
Dynamic tool: {name}

{description}

Auto-generated by Mortal Agent ToolSmith.
"""

import subprocess
import json
from typing import Dict, Any


def execute(**kwargs) -> str:
    """
    Execute the {name} tool.
    
    Args:
        **kwargs: Tool parameters as defined in schema
    
    Returns:
        Result string
    """
    # TODO: Implement tool logic
    result = "Tool not yet implemented"
    return result


# Tool schema for registration
SCHEMA = {{
    "type": "object",
    "properties": {{
        # Add your parameters here
        # Example:
        # "query": {{
        #     "type": "string",
        #     "description": "Search query"
        # }}
    }},
    "required": []
}}


if __name__ == "__main__":
    # Test the tool
    print(execute())
'''
