"""
Mortal Agent - The Core Agent Loop.

The "Mortal" Philosophy:
- Standard AI agents run as continuous daemons, hogging RAM and CPU
- This agent is ephemeral - it wakes up, thinks, acts, and dies
- Keeps RAM free for your daily tasks
- Relies on the "Immortal Brain" (llama.cpp server) for instant wake states

Wake State:
1. Cron triggers agent.py
2. Script loads recent memory and state
3. Script queries Brain via OpenAI-compatible API
4. Script executes any tool calls
5. Script writes to memory if action taken
6. Script exits (dies)
"""

import json
import datetime
import subprocess
from typing import Optional, List, Dict, Any
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

try:
    import openai
except ImportError:
    logger.error("openai package not installed. Run: pip install openai")
    raise


class MortalAgent:
    """
    The Mortal Agent - ephemeral, efficient, self-evolving.
    
    This class represents one "wake cycle" of the agent.
    It wakes up, processes any tasks, and dies.
    """
    
    def __init__(
        self,
        config,  # MortalAgentConfig
        memory_manager=None,
        project_manager=None,
        tool_registry=None
    ):
        self.config = config
        
        # Initialize components
        from mortal_agent.core.memory import MemoryManager
        from mortal_agent.core.projects import ProjectManager
        from mortal_agent.core.tools import ToolRegistry
        
        self.memory = memory_manager or MemoryManager(
            memory_file=config.memory.file_path,
            short_term_limit=config.memory.short_term_limit,
            max_search_results=config.memory.max_search_results,
            max_entry_size=config.memory.max_entry_size
        )
        
        self.projects = project_manager or ProjectManager(
            projects_file=config.projects_file
        )
        
        self.tools = tool_registry or ToolRegistry(
            registry_file=config.tool_registry_file,
            tools_dir=config.agent.tools_dir
        )
        
        # Connect to the Immortal Brain
        self.client = openai.OpenAI(
            base_url=config.brain.base_url,
            api_key=config.brain.api_key,
            timeout=config.brain.timeout
        )
        
        self.action_taken = False
        self.final_summary = "No action."
        self.tools_used: List[str] = []
    
    def _build_system_prompt(self) -> str:
        """Build the system prompt with current context."""
        recent_memory = self.memory.get_short_term_memory()
        active_projects = self.projects.format_for_prompt()
        
        return f"""You are a self-evolving AI agent running on an old laptop with limited resources.
You operate on a "mortal" architecture - you wake up, think, act, and die. Each wake cycle is precious.

### RECENT CONTEXT (Last {self.config.memory.short_term_limit} Memories):
{recent_memory}

### ACTIVE PROJECTS:
{active_projects}

### RULES:
1. **Check ACTIVE PROJECTS first**. If status is RESEARCHING, use 'web_search' and 'update_project'. If CODING, write code using 'execute_bash' or 'write_file'.
2. **If you lack a capability**, use 'create_project' to plan a new tool. This is your primary way to grow.
3. **If you need to recall old details**, use 'search_memory' to deep search your history.
4. **If no tasks are due and system is normal**, DO NOT USE TOOLS. Just reply with a short status. This is the "NOP" optimization - we don't want to fill memory with noise.
5. **Keep responses concise**. You're running on limited hardware.
6. **When creating tools**, always register them with 'register_tool' after the code is written.
7. **Be resource-conscious**. Avoid commands that consume high CPU/memory for long periods.

### AVAILABLE CAPABILITIES:
- search_memory: Deep search past events
- web_search: Search the web for information
- create_project: Start a new R&D initiative
- update_project: Update project status
- register_tool: Add a new tool to your capabilities
- execute_bash: Run system commands
- write_file: Create or modify files
- read_file: Read file contents
"""
    
    def _dispatch_tool(self, name: str, args: Dict[str, Any]) -> str:
        """Dispatch a tool call to the appropriate handler."""
        self.tools_used.append(name)
        self.action_taken = True
        
        logger.info(f"Tool call: {name}({args})")
        
        # Core tool implementations
        if name == "search_memory":
            return self.memory.search_deep_memory(args.get("keyword", ""))
        
        elif name == "web_search":
            return self._tool_web_search(args.get("query", ""))
        
        elif name == "create_project":
            project = self.projects.create_project(
                goal=args.get("goal", ""),
                reasoning=args.get("reasoning", ""),
                tool_name=args.get("tool_name", "")
            )
            return f"Project created: {project.id}\nGoal: {project.goal}"
        
        elif name == "update_project":
            result = self.projects.update_project(
                project_id=args.get("pid", ""),
                status=args.get("status"),
                notes=args.get("notes", "")
            )
            if result:
                return f"Project {args.get('pid')} updated to {args.get('status')}"
            return "Project not found"
        
        elif name == "register_tool":
            return self.tools.register_tool(
                name=args.get("name", ""),
                description=args.get("desc", ""),
                parameters=args.get("schema", {})
            )
        
        elif name == "execute_bash":
            return self._tool_execute_bash(args.get("cmd", ""))
        
        elif name == "write_file":
            return self._tool_write_file(
                path=args.get("path", ""),
                content=args.get("content", "")
            )
        
        elif name == "read_file":
            return self._tool_read_file(args.get("path", ""))
        
        else:
            # Try to load dynamic tool
            dynamic_tool = self.tools.load_tool_module(name)
            if dynamic_tool:
                try:
                    return str(dynamic_tool(**args))
                except Exception as e:
                    return f"Dynamic tool error: {str(e)}"
            
            return f"Unknown tool: {name}"
    
    def _tool_web_search(self, query: str) -> str:
        """Perform a web search using DuckDuckGo."""
        try:
            # Use duckduckgo-search
            result = subprocess.run(
                ["python3", "-m", "duckduckgo_search", "-j", query],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                # Truncate to save tokens
                output = result.stdout
                if len(output) > 2000:
                    output = output[:2000] + "\n... (truncated)"
                return output
            else:
                return f"Search failed: {result.stderr}"
                
        except subprocess.TimeoutExpired:
            return "Search timeout (30s)"
        except FileNotFoundError:
            return "Error: duckduckgo-search not installed. Run: pip install duckduckgo-search"
        except Exception as e:
            return f"Search error: {str(e)}"
    
    def _tool_execute_bash(self, cmd: str) -> str:
        """Execute a bash command."""
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            output = f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}\nEXIT_CODE: {result.returncode}"
            
            # Truncate if too long
            if len(output) > 4000:
                output = output[:4000] + "\n... (truncated)"
            
            return output
            
        except subprocess.TimeoutExpired:
            return "Command timeout (120s)"
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _tool_write_file(self, path: str, content: str) -> str:
        """Write content to a file."""
        try:
            # Ensure directory exists
            import os
            os.makedirs(os.path.dirname(path), exist_ok=True)
            
            with open(path, "w") as f:
                f.write(content)
            
            return f"Successfully wrote {len(content)} characters to {path}"
            
        except Exception as e:
            return f"Error writing file: {str(e)}"
    
    def _tool_read_file(self, path: str) -> str:
        """Read content from a file."""
        try:
            with open(path, "r") as f:
                content = f.read()
            
            # Truncate if too long
            if len(content) > 4000:
                content = content[:4000] + "\n... (truncated)"
            
            return content
            
        except FileNotFoundError:
            return f"File not found: {path}"
        except Exception as e:
            return f"Error reading file: {str(e)}"
    
    def run(self, task: Optional[str] = None) -> str:
        """
        Run one wake cycle of the agent.
        
        Args:
            task: Optional specific task to perform
        
        Returns:
            Final summary of what happened
        """
        logger.info(f"Agent waking up... (task: {task or 'routine heartbeat'})")
        
        # Get all available tools
        all_tools = self.tools.get_all_tools()
        
        # Build conversation
        messages = [
            {"role": "system", "content": self._build_system_prompt()},
            {"role": "user", "content": f"Current Task: {task if task else 'Routine Heartbeat Check'}"}
        ]
        
        # Main execution loop
        for loop_count in range(self.config.agent.max_internal_loops):
            try:
                response = self.client.chat.completions.create(
                    model="local-model",  # llama.cpp accepts any model name
                    messages=messages,
                    tools=all_tools,
                    tool_choice="auto"
                )
                
                msg = response.choices[0].message
                messages.append(msg.to_dict() if hasattr(msg, 'to_dict') else msg)
                
                # Handle tool calls
                if msg.tool_calls:
                    for tool_call in msg.tool_calls:
                        func_name = tool_call.function.name
                        func_args = json.loads(tool_call.function.arguments)
                        
                        # Execute tool
                        result = self._dispatch_tool(func_name, func_args)
                        
                        # Add result to conversation
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "name": func_name,
                            "content": result
                        })
                else:
                    # No tools called - agent is done
                    self.final_summary = msg.content or "No response"
                    break
                    
            except openai.APIConnectionError as e:
                logger.error(f"Cannot connect to Brain: {e}")
                self.final_summary = f"Error: Cannot connect to Brain at {self.config.brain.base_url}"
                break
            except openai.APITimeoutError:
                logger.error("Brain request timeout")
                self.final_summary = "Error: Brain request timeout"
                break
            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                self.final_summary = f"Error: {str(e)}"
                break
        
        # Sleep phase - write memory if action was taken
        if self.action_taken:
            self.memory.append_memory(
                summary=self.final_summary,
                action_taken=True,
                tools_used=self.tools_used
            )
            logger.info(f"Memory updated. Going to sleep.")
        else:
            logger.info(f"NOP - No action taken. Going to sleep.")
        
        return self.final_summary
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the agent."""
        return {
            "timestamp": str(datetime.datetime.now()),
            "memory_stats": self.memory.get_stats(),
            "project_stats": self.projects.get_stats(),
            "tool_stats": self.tools.get_stats(),
            "brain_url": self.config.brain.base_url,
            "last_action": self.final_summary,
            "tools_used_this_cycle": self.tools_used
        }
