#!/usr/bin/env python3
"""
Example: Creating a custom tool for Mortal Agent.

This shows how to create a custom tool that can be registered
with the agent for dynamic capabilities.
"""

from mortal_agent.core.tools import create_tool_template
import os


def create_weather_tool():
    """Create a weather checking tool template."""
    
    template = '''"""
Dynamic tool: weather_check

Check the current weather for a location using wttr.in.
"""

import subprocess
import json
from typing import Dict, Any


def execute(location: str = "") -> str:
    """
    Check the weather for a location.
    
    Args:
        location: City name or coordinates (e.g., "London", "40.7,-74.0")
    
    Returns:
        Weather information string
    """
    if not location:
        return "Error: No location specified"
    
    try:
        # Use wttr.in for weather (no API key needed)
        result = subprocess.run(
            ["curl", "-s", f"wttr.in/{location}?format=3"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            return f"Weather: {result.stdout.strip()}"
        else:
            return f"Error getting weather: {result.stderr}"
            
    except subprocess.TimeoutExpired:
        return "Error: Weather request timeout"
    except FileNotFoundError:
        return "Error: curl not found. Install curl."
    except Exception as e:
        return f"Error: {str(e)}"


# Tool schema for registration
SCHEMA = {
    "type": "object",
    "properties": {
        "location": {
            "type": "string",
            "description": "City name or coordinates to check weather for"
        }
    },
    "required": ["location"]
}


if __name__ == "__main__":
    # Test the tool
    print(execute("London"))
'''
    
    return template


def main():
    """Demonstrate tool creation."""
    print("=" * 50)
    print("Creating Custom Tool: weather_check")
    print("=" * 50)
    
    # Generate template
    template = create_weather_tool()
    
    # Show the template
    print("\nGenerated tool template:\n")
    print("-" * 40)
    print(template)
    print("-" * 40)
    
    # Instructions for registration
    print("\nTo use this tool:")
    print("1. Save to ~/.mortal_agent/tools/weather_check.py")
    print("2. Run: mortal-agent tool register weather_check --description 'Check weather'")
    print("3. The agent can now use 'weather_check' in future wake cycles")


if __name__ == "__main__":
    main()
