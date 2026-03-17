#!/usr/bin/env python3
"""
Example: Basic usage of Mortal Agent.

This demonstrates how to use the Mortal Agent programmatically.
"""

import os
import sys

# Add parent directory to path for local development
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mortal_agent import MortalAgent
from mortal_agent.utils.config import load_config, MortalAgentConfig, BrainConfig, MemoryConfig, AgentConfig


def example_basic_run():
    """Run a basic wake cycle."""
    print("=" * 50)
    print("Example: Basic Wake Cycle")
    print("=" * 50)
    
    # Load default configuration
    config = load_config()
    
    # Create agent
    agent = MortalAgent(config=config)
    
    # Run with a task
    result = agent.run(task="Check current time and report")
    
    print(f"\nResult: {result}")
    print(f"Tools used: {agent.tools_used}")


def example_custom_config():
    """Use custom configuration."""
    print("\n" + "=" * 50)
    print("Example: Custom Configuration")
    print("=" * 50)
    
    # Create custom configuration
    config = MortalAgentConfig(
        brain=BrainConfig(
            host="127.0.0.1",
            port=8000,
            model_path="/path/to/model.gguf",
            context_size=2048
        ),
        memory=MemoryConfig(
            short_term_limit=3,
            max_search_results=3
        ),
        agent=AgentConfig(
            max_internal_loops=2,
            log_level="DEBUG"
        )
    )
    
    # The __post_init__ will set up paths
    config.__post_init__()
    
    print(f"Base directory: {config.base_dir}")
    print(f"Memory file: {config.memory.file_path}")
    print(f"Brain URL: {config.brain.base_url}")


def example_memory_management():
    """Direct memory management."""
    print("\n" + "=" * 50)
    print("Example: Memory Management")
    print("=" * 50)
    
    from mortal_agent.core.memory import MemoryManager
    import tempfile
    
    # Create temporary memory file for demo
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
        memory_file = f.name
    
    try:
        # Create memory manager
        memory = MemoryManager(
            memory_file=memory_file,
            short_term_limit=5
        )
        
        # Add some entries
        memory.append_memory(
            summary="Checked disk space - 45% used",
            action_taken=True,
            tools_used=["execute_bash"]
        )
        
        memory.append_memory(
            summary="Searched for Bitcoin price - $42,000",
            action_taken=True,
            tools_used=["web_search"]
        )
        
        # Get recent memory
        recent = memory.get_short_term_memory()
        print(f"Recent memory:\n{recent}")
        
        # Search memory
        results = memory.search_deep_memory("Bitcoin")
        print(f"\nSearch results:\n{results}")
        
        # Get stats
        stats = memory.get_stats()
        print(f"\nMemory stats: {stats}")
        
    finally:
        os.unlink(memory_file)


def example_project_management():
    """Direct project management."""
    print("\n" + "=" * 50)
    print("Example: Project Management")
    print("=" * 50)
    
    from mortal_agent.core.projects import ProjectManager, ProjectStatus
    import tempfile
    
    # Create temporary projects file for demo
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        f.write("[]")
        projects_file = f.name
    
    try:
        # Create project manager
        pm = ProjectManager(projects_file=projects_file)
        
        # Create a project
        project = pm.create_project(
            goal="Create a tool to track cryptocurrency prices",
            reasoning="Need to monitor Bitcoin and Ethereum prices",
            tool_name="crypto_price"
        )
        
        print(f"Created project: {project.id}")
        print(f"Status: {project.status}")
        
        # Update project
        updated = pm.update_project(
            project_id=project.id,
            status=ProjectStatus.CODING,
            notes="Found CoinGecko API, starting implementation"
        )
        
        print(f"\nUpdated status: {updated.status}")
        
        # List projects
        projects = pm.list_projects()
        print(f"\nActive projects: {len(projects)}")
        
        for p in projects:
            print(f"  - {p.id}: {p.goal} [{p.status}]")
        
    finally:
        os.unlink(projects_file)


def example_tool_registry():
    """Direct tool registry usage."""
    print("\n" + "=" * 50)
    print("Example: Tool Registry")
    print("=" * 50)
    
    from mortal_agent.core.tools import ToolRegistry
    import tempfile
    
    # Create temporary files for demo
    with tempfile.TemporaryDirectory() as tmpdir:
        registry_file = os.path.join(tmpdir, "registry.json")
        tools_dir = os.path.join(tmpdir, "tools")
        os.makedirs(tools_dir)
        
        with open(registry_file, 'w') as f:
            f.write("[]")
        
        # Create registry
        registry = ToolRegistry(
            registry_file=registry_file,
            tools_dir=tools_dir
        )
        
        # List core tools
        tools = registry.list_tools()
        core_tools = [t for t in tools if t["type"] == "core"]
        
        print(f"Core tools available: {len(core_tools)}")
        for t in core_tools[:3]:
            print(f"  - {t['name']}: {t['description'][:50]}...")
        
        # Register a custom tool
        result = registry.register_tool(
            name="my_custom_tool",
            description="A custom tool for demonstration",
            parameters={
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": "Input to process"
                    }
                },
                "required": ["input"]
            }
        )
        
        print(f"\nTool registration: {result}")
        
        # Verify it's in the list
        tools = registry.list_tools()
        dynamic_tools = [t for t in tools if t["type"] == "dynamic"]
        print(f"Dynamic tools: {len(dynamic_tools)}")


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("  MORTAL AGENT - USAGE EXAMPLES")
    print("=" * 60)
    
    # Run examples
    # Note: example_basic_run() requires a running Brain server
    # example_basic_run()
    
    example_custom_config()
    example_memory_management()
    example_project_management()
    example_tool_registry()
    
    print("\n" + "=" * 60)
    print("  Examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
