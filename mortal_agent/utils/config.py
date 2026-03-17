"""
Configuration management for Mortal Agent.

Supports multiple configuration sources with priority:
1. Environment variables (highest priority)
2. .env file in config directory
3. config.yaml file
4. Default values (lowest priority)
"""

import os
import json
import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import logging

logger = logging.getLogger(__name__)


@dataclass
class BrainConfig:
    """Configuration for the Immortal Brain (llama.cpp server)."""
    host: str = "127.0.0.1"
    port: int = 8000
    model_path: str = ""
    context_size: int = 4096
    n_gpu_layers: int = -1  # -1 for all layers
    api_key: str = "not-needed"
    timeout: int = 120
    
    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}/v1"


@dataclass
class MemoryConfig:
    """Configuration for the memory system."""
    file_path: str = ""
    short_term_limit: int = 5
    max_search_results: int = 5
    max_entry_size: int = 2000  # Truncate to save tokens


@dataclass
class AgentConfig:
    """Configuration for the agent behavior."""
    max_internal_loops: int = 4
    wake_interval_minutes: int = 5
    log_level: str = "INFO"
    tools_dir: str = ""


@dataclass
class MortalAgentConfig:
    """Main configuration container."""
    brain: BrainConfig = field(default_factory=BrainConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    
    # Paths
    base_dir: str = ""
    projects_file: str = ""
    tool_registry_file: str = ""
    
    def __post_init__(self):
        """Set up derived paths after initialization."""
        if not self.base_dir:
            self.base_dir = os.path.expanduser("~/.mortal_agent")
        
        if not self.memory.file_path:
            self.memory.file_path = os.path.join(self.base_dir, "memory.jsonl")
        
        if not self.projects_file:
            self.projects_file = os.path.join(self.base_dir, "projects.json")
            
        if not self.tool_registry_file:
            self.tool_registry_file = os.path.join(self.base_dir, "tool_registry.json")
            
        if not self.agent.tools_dir:
            self.agent.tools_dir = os.path.join(self.base_dir, "tools")


class ConfigLoader:
    """Loads configuration from multiple sources."""
    
    ENV_PREFIX = "MORTAL_"
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path) if config_path else None
        self._load_dotenv()
    
    def _load_dotenv(self):
        """Load .env file if exists."""
        try:
            from dotenv import load_dotenv
            
            # Try multiple locations
            locations = [
                self.config_path / ".env" if self.config_path else None,
                Path.home() / ".mortal_agent" / ".env",
                Path.cwd() / ".env",
            ]
            
            for loc in locations:
                if loc and loc.exists():
                    load_dotenv(loc)
                    logger.debug(f"Loaded .env from {loc}")
                    break
        except ImportError:
            logger.warning("python-dotenv not installed, skipping .env loading")
    
    def _get_env(self, key: str, default: Any = None) -> Any:
        """Get environment variable with prefix."""
        return os.environ.get(f"{self.ENV_PREFIX}{key}", default)
    
    def load(self) -> MortalAgentConfig:
        """Load configuration from all sources."""
        config = MortalAgentConfig()
        
        # Load from YAML if exists
        yaml_config = self._load_yaml()
        if yaml_config:
            config = self._merge_config(config, yaml_config)
        
        # Override with environment variables
        config = self._apply_env_overrides(config)
        
        return config
    
    def _load_yaml(self) -> Optional[Dict]:
        """Load configuration from YAML file."""
        if not self.config_path:
            return None
            
        yaml_file = self.config_path / "config.yaml"
        if not yaml_file.exists():
            yaml_file = Path.home() / ".mortal_agent" / "config.yaml"
        
        if yaml_file.exists():
            try:
                with open(yaml_file) as f:
                    return yaml.safe_load(f)
            except Exception as e:
                logger.error(f"Failed to load YAML config: {e}")
        
        return None
    
    def _merge_config(self, config: MortalAgentConfig, yaml_dict: Dict) -> MortalAgentConfig:
        """Merge YAML configuration into dataclass config."""
        # Brain config
        if "brain" in yaml_dict:
            for key, value in yaml_dict["brain"].items():
                if hasattr(config.brain, key):
                    setattr(config.brain, key, value)
        
        # Memory config
        if "memory" in yaml_dict:
            for key, value in yaml_dict["memory"].items():
                if hasattr(config.memory, key):
                    setattr(config.memory, key, value)
        
        # Agent config
        if "agent" in yaml_dict:
            for key, value in yaml_dict["agent"].items():
                if hasattr(config.agent, key):
                    setattr(config.agent, key, value)
        
        # Top-level paths
        for key in ["base_dir", "projects_file", "tool_registry_file"]:
            if key in yaml_dict:
                setattr(config, key, yaml_dict[key])
        
        return config
    
    def _apply_env_overrides(self, config: MortalAgentConfig) -> MortalAgentConfig:
        """Apply environment variable overrides."""
        # Brain settings
        if self._get_env("BRAIN_HOST"):
            config.brain.host = self._get_env("BRAIN_HOST")
        if self._get_env("BRAIN_PORT"):
            config.brain.port = int(self._get_env("BRAIN_PORT"))
        if self._get_env("MODEL_PATH"):
            config.brain.model_path = self._get_env("MODEL_PATH")
        if self._get_env("CONTEXT_SIZE"):
            config.brain.context_size = int(self._get_env("CONTEXT_SIZE"))
        if self._get_env("API_KEY"):
            config.brain.api_key = self._get_env("API_KEY")
        
        # Memory settings
        if self._get_env("MEMORY_FILE"):
            config.memory.file_path = self._get_env("MEMORY_FILE")
        if self._get_env("SHORT_TERM_LIMIT"):
            config.memory.short_term_limit = int(self._get_env("SHORT_TERM_LIMIT"))
        
        # Agent settings
        if self._get_env("BASE_DIR"):
            config.base_dir = self._get_env("BASE_DIR")
        if self._get_env("MAX_LOOPS"):
            config.agent.max_internal_loops = int(self._get_env("MAX_LOOPS"))
        if self._get_env("LOG_LEVEL"):
            config.agent.log_level = self._get_env("LOG_LEVEL")
        
        return config


def load_config(config_path: Optional[str] = None) -> MortalAgentConfig:
    """Convenience function to load configuration."""
    loader = ConfigLoader(config_path)
    return loader.load()
