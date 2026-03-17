"""
Project Management - ToolSmith State Machine.

The agent can create its own tools following a State Machine logic:

1. Gap Analysis: Agent realizes it needs a capability
2. Initiation: Agent calls create_project. Status: RESEARCHING
3. Research: Agent researches via web_search, updates to CODING
4. Creation: Agent writes code, registers tool
5. Evolution: New tool added to tool_registry.json

State Flow:
    RESEARCHING -> CODING -> TESTING -> COMPLETED
                  └-> FAILED (can retry)
"""

import os
import json
import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ProjectStatus(str, Enum):
    """Valid project states."""
    RESEARCHING = "RESEARCHING"
    CODING = "CODING"
    TESTING = "TESTING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PAUSED = "PAUSED"


@dataclass
class Project:
    """A project to create a new tool or capability."""
    id: str
    goal: str
    reasoning: str
    status: str = ProjectStatus.RESEARCHING
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""
    attempts: int = 0
    max_attempts: int = 3
    research_findings: str = ""
    code_path: str = ""
    tool_name: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = str(datetime.datetime.now())
        if not self.updated_at:
            self.updated_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "goal": self.goal,
            "reasoning": self.reasoning,
            "status": self.status,
            "notes": self.notes,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "attempts": self.attempts,
            "max_attempts": self.max_attempts,
            "research_findings": self.research_findings,
            "code_path": self.code_path,
            "tool_name": self.tool_name
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Project":
        return cls(
            id=data.get("id", ""),
            goal=data.get("goal", ""),
            reasoning=data.get("reasoning", ""),
            status=data.get("status", ProjectStatus.RESEARCHING),
            notes=data.get("notes", ""),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            attempts=data.get("attempts", 0),
            max_attempts=data.get("max_attempts", 3),
            research_findings=data.get("research_findings", ""),
            code_path=data.get("code_path", ""),
            tool_name=data.get("tool_name", "")
        )


class ProjectManager:
    """
    Manages R&D projects for the ToolSmith capability.
    
    Projects are stored in projects.json and represent the agent's
    self-improvement initiatives - creating new tools it needs.
    """
    
    def __init__(self, projects_file: str):
        self.projects_file = projects_file
        self._ensure_file()
    
    def _ensure_file(self):
        """Create projects file if it doesn't exist."""
        os.makedirs(os.path.dirname(self.projects_file), exist_ok=True)
        if not os.path.exists(self.projects_file):
            self._save_projects([])
            logger.info(f"Created projects file: {self.projects_file}")
    
    def _load_projects(self) -> List[Dict[str, Any]]:
        """Load projects from file."""
        try:
            with open(self.projects_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def _save_projects(self, projects: List[Dict[str, Any]]):
        """Save projects to file."""
        with open(self.projects_file, "w") as f:
            json.dump(projects, f, indent=2)
    
    def list_projects(
        self,
        status: Optional[str] = None,
        include_completed: bool = False
    ) -> List[Project]:
        """
        List all projects, optionally filtered by status.
        
        Args:
            status: Filter by specific status
            include_completed: Whether to include completed projects
        
        Returns:
            List of Project objects
        """
        projects_data = self._load_projects()
        projects = [Project.from_dict(p) for p in projects_data]
        
        if status:
            projects = [p for p in projects if p.status == status]
        
        if not include_completed:
            projects = [p for p in projects if p.status != ProjectStatus.COMPLETED]
        
        return projects
    
    def get_active_projects(self) -> List[Project]:
        """Get all projects that need attention."""
        return self.list_projects(include_completed=False)
    
    def get_project(self, project_id: str) -> Optional[Project]:
        """Get a specific project by ID."""
        projects = self._load_projects()
        for p in projects:
            if p.get("id") == project_id:
                return Project.from_dict(p)
        return None
    
    def create_project(
        self,
        goal: str,
        reasoning: str,
        tool_name: str = ""
    ) -> Project:
        """
        Create a new R&D project.
        
        Args:
            goal: What the project aims to achieve
            reasoning: Why this project is needed
            tool_name: Suggested name for the resulting tool
        
        Returns:
            The created Project object
        """
        project = Project(
            id=f"proj_{int(datetime.datetime.now().timestamp())}",
            goal=goal,
            reasoning=reasoning,
            tool_name=tool_name
        )
        
        projects = self._load_projects()
        projects.append(project.to_dict())
        self._save_projects(projects)
        
        logger.info(f"Created project: {project.id} - {goal}")
        return project
    
    def update_project(
        self,
        project_id: str,
        status: Optional[str] = None,
        notes: Optional[str] = None,
        research_findings: Optional[str] = None,
        code_path: Optional[str] = None,
        increment_attempt: bool = False
    ) -> Optional[Project]:
        """
        Update a project's state.
        
        Args:
            project_id: ID of project to update
            status: New status (must be valid ProjectStatus)
            notes: Additional notes to append
            research_findings: Research findings to record
            code_path: Path to created code file
            increment_attempt: Whether to increment attempt counter
        
        Returns:
            Updated Project or None if not found
        """
        projects = self._load_projects()
        
        for i, p in enumerate(projects):
            if p.get("id") == project_id:
                # Update fields
                if status:
                    p["status"] = status
                if notes:
                    existing_notes = p.get("notes", "")
                    p["notes"] = f"{existing_notes}\n[{datetime.datetime.now()}] {notes}".strip()
                if research_findings:
                    p["research_findings"] = research_findings
                if code_path:
                    p["code_path"] = code_path
                if increment_attempt:
                    p["attempts"] = p.get("attempts", 0) + 1
                
                p["updated_at"] = str(datetime.datetime.now())
                
                projects[i] = p
                self._save_projects(projects)
                
                logger.info(f"Updated project {project_id}: status={status or 'unchanged'}")
                return Project.from_dict(p)
        
        logger.warning(f"Project not found: {project_id}")
        return None
    
    def advance_project(self, project_id: str) -> Optional[Project]:
        """
        Advance project to next logical state.
        
        RESEARCHING -> CODING -> TESTING -> COMPLETED
        """
        project = self.get_project(project_id)
        if not project:
            return None
        
        transitions = {
            ProjectStatus.RESEARCHING: ProjectStatus.CODING,
            ProjectStatus.CODING: ProjectStatus.TESTING,
            ProjectStatus.TESTING: ProjectStatus.COMPLETED
        }
        
        next_status = transitions.get(project.status)
        if next_status:
            return self.update_project(project_id, status=next_status)
        
        return project
    
    def fail_project(self, project_id: str, reason: str) -> Optional[Project]:
        """
        Mark a project as failed.
        
        Will auto-retry if attempts < max_attempts.
        """
        project = self.get_project(project_id)
        if not project:
            return None
        
        new_attempts = project.attempts + 1
        
        if new_attempts < project.max_attempts:
            # Retry - go back to researching
            return self.update_project(
                project_id,
                status=ProjectStatus.RESEARCHING,
                notes=f"Attempt {new_attempts} failed: {reason}. Retrying...",
                increment_attempt=True
            )
        else:
            # Max attempts reached
            return self.update_project(
                project_id,
                status=ProjectStatus.FAILED,
                notes=f"All attempts exhausted. Last failure: {reason}"
            )
    
    def delete_project(self, project_id: str) -> bool:
        """Delete a project."""
        projects = self._load_projects()
        original_count = len(projects)
        
        projects = [p for p in projects if p.get("id") != project_id]
        
        if len(projects) < original_count:
            self._save_projects(projects)
            logger.info(f"Deleted project: {project_id}")
            return True
        
        return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get project statistics."""
        projects = self._load_projects()
        
        status_counts = {}
        for p in projects:
            status = p.get("status", "UNKNOWN")
            status_counts[status] = status_counts.get(status, 0) + 1
        
        return {
            "total": len(projects),
            "by_status": status_counts,
            "active": sum(1 for p in projects if p.get("status") not in [ProjectStatus.COMPLETED, ProjectStatus.FAILED])
        }
    
    def format_for_prompt(self) -> str:
        """Format active projects for injection into system prompt."""
        projects = self.get_active_projects()
        
        if not projects:
            return "No active projects."
        
        formatted = []
        for p in projects:
            formatted.append(
                f"**{p.id}** [{p.status}]\n"
                f"  Goal: {p.goal}\n"
                f"  Notes: {p.notes[:200]}..." if len(p.notes) > 200 else f"  Notes: {p.notes}"
            )
        
        return "\n\n".join(formatted)
