"""
Tests for Mortal Agent.
"""

import pytest
import json
import os
import tempfile
from pathlib import Path

from mortal_agent.core.memory import MemoryManager, MemoryEntry
from mortal_agent.core.projects import ProjectManager, Project, ProjectStatus
from mortal_agent.core.tools import ToolRegistry, ToolSchema
from mortal_agent.utils.config import MortalAgentConfig, BrainConfig, MemoryConfig, AgentConfig


class TestMemoryManager:
    """Tests for the Memory Manager."""
    
    @pytest.fixture
    def temp_memory_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            f.write("")
            yield f.name
        os.unlink(f.name)
    
    @pytest.fixture
    def memory_manager(self, temp_memory_file):
        return MemoryManager(
            memory_file=temp_memory_file,
            short_term_limit=5,
            max_search_results=5
        )
    
    def test_append_memory(self, memory_manager):
        """Test appending to memory."""
        result = memory_manager.append_memory(
            summary="Test action",
            action_taken=True
        )
        assert result is True
        
        # Verify entry was written
        entries = memory_manager.get_recent_entries(1)
        assert len(entries) == 1
        assert entries[0].summary == "Test action"
    
    def test_nop_optimization(self, memory_manager):
        """Test that NOP entries are not written."""
        result = memory_manager.append_memory(
            summary="No action",
            action_taken=False
        )
        assert result is False
        
        entries = memory_manager.get_recent_entries(1)
        assert len(entries) == 0
    
    def test_short_term_memory(self, memory_manager):
        """Test retrieving short-term memory."""
        for i in range(3):
            memory_manager.append_memory(
                summary=f"Action {i}",
                action_taken=True
            )
        
        recent = memory_manager.get_short_term_memory()
        assert "Action 2" in recent
    
    def test_deep_search(self, memory_manager):
        """Test deep memory search."""
        memory_manager.append_memory(
            summary="Bitcoin price check",
            action_taken=True
        )
        memory_manager.append_memory(
            summary="Weather forecast",
            action_taken=True
        )
        
        result = memory_manager.search_deep_memory("Bitcoin")
        assert "Bitcoin" in result
    
    def test_get_stats(self, memory_manager):
        stats = memory_manager.get_stats()
        assert "exists" in stats
        assert stats["exists"] is True


class TestProjectManager:
    """Tests for the Project Manager."""
    
    @pytest.fixture
    def temp_projects_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("[]")
            yield f.name
        os.unlink(f.name)
    
    @pytest.fixture
    def project_manager(self, temp_projects_file):
        return ProjectManager(projects_file=temp_projects_file)
    
    def test_create_project(self, project_manager):
        """Test creating a project."""
        project = project_manager.create_project(
            goal="Test goal",
            reasoning="Test reasoning"
        )
        
        assert project.id.startswith("proj_")
        assert project.status == ProjectStatus.RESEARCHING
        assert project.goal == "Test goal"
    
    def test_update_project(self, project_manager):
        """Test updating a project."""
        project = project_manager.create_project(
            goal="Test goal",
            reasoning="Test reasoning"
        )
        
        updated = project_manager.update_project(
            project_id=project.id,
            status=ProjectStatus.CODING,
            notes="Progress made"
        )
        
        assert updated is not None
        assert updated.status == ProjectStatus.CODING
        assert "Progress made" in updated.notes
    
    def test_list_projects(self, project_manager):
        """Test listing projects."""
        project_manager.create_project(goal="Goal 1", reasoning="Reason 1")
        project_manager.create_project(goal="Goal 2", reasoning="Reason 2")
        
        projects = project_manager.list_projects()
        assert len(projects) == 2
    
    def test_get_stats(self, project_manager):
        project_manager.create_project(goal="Goal 1", reasoning="Reason 1")
        
        stats = project_manager.get_stats()
        assert stats["total"] >= 1


class TestToolRegistry:
    """Tests for the Tool Registry."""
    
    @pytest.fixture
    def temp_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            registry_file = os.path.join(tmpdir, "tool_registry.json")
            tools_dir = os.path.join(tmpdir, "tools")
            os.makedirs(tools_dir)
            
            with open(registry_file, 'w') as f:
                f.write("[]")
            
            yield registry_file, tools_dir
    
    @pytest.fixture
    def tool_registry(self, temp_files):
        registry_file, tools_dir = temp_files
        return ToolRegistry(
            registry_file=registry_file,
            tools_dir=tools_dir
        )
    
    def test_core_tools_available(self, tool_registry):
        """Test that core tools are available."""
        tools = tool_registry.get_all_tools()
        tool_names = [t["function"]["name"] for t in tools]
        
        assert "search_memory" in tool_names
        assert "web_search" in tool_names
        assert "execute_bash" in tool_names
    
    def test_register_tool(self, tool_registry):
        """Test registering a new tool."""
        result = tool_registry.register_tool(
            name="test_tool",
            description="A test tool",
            parameters={
                "type": "object",
                "properties": {
                    "input": {"type": "string"}
                }
            }
        )
        
        assert result["success"] is True
        
        # Verify tool is in list
        tools = tool_registry.list_tools()
        tool_names = [t["name"] for t in tools]
        assert "test_tool" in tool_names
    
    def test_duplicate_tool_rejected(self, tool_registry):
        """Test that duplicate tools are rejected."""
        tool_registry.register_tool(
            name="duplicate_tool",
            description="First",
            parameters={}
        )
        
        result = tool_registry.register_tool(
            name="duplicate_tool",
            description="Second",
            parameters={}
        )
        
        assert result["success"] is False
    
    def test_unregister_tool(self, tool_registry):
        """Test unregistering a tool."""
        tool_registry.register_tool(
            name="to_remove",
            description="Will be removed",
            parameters={}
        )
        
        result = tool_registry.unregister_tool("to_remove")
        assert result["success"] is True


class TestConfig:
    """Tests for configuration."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = MortalAgentConfig()
        
        assert config.brain.host == "127.0.0.1"
        assert config.brain.port == 8000
        assert config.memory.short_term_limit == 5
        assert config.agent.max_internal_loops == 4
    
    def test_config_paths_auto_set(self):
        """Test that paths are auto-set."""
        config = MortalAgentConfig()
        config.__post_init__()
        
        assert "mortal_agent" in config.base_dir
        assert config.memory.file_path.endswith("memory.jsonl")
        assert config.projects_file.endswith("projects.json")


class TestMemoryEntry:
    """Tests for MemoryEntry dataclass."""
    
    def test_memory_entry_creation(self):
        """Test creating a memory entry."""
        entry = MemoryEntry(
            timestamp="2024-01-15 12:00:00",
            summary="Test entry",
            action_taken=True
        )
        
        assert entry.timestamp == "2024-01-15 12:00:00"
        assert entry.summary == "Test entry"
        assert entry.tools_used == []
        assert entry.metadata == {}
    
    def test_memory_entry_serialization(self):
        """Test serializing and deserializing entry."""
        original = MemoryEntry(
            timestamp="2024-01-15 12:00:00",
            summary="Test entry",
            action_taken=True,
            tools_used=["web_search"],
            metadata={"key": "value"}
        )
        
        # To dict and back
        data = original.to_dict()
        restored = MemoryEntry.from_dict(data)
        
        assert restored.timestamp == original.timestamp
        assert restored.summary == original.summary
        assert restored.tools_used == original.tools_used
        assert restored.metadata == original.metadata


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
