"""
Template Configuration Models
Consolidated from multiple locations:
- templates/loader.py
- infrastructure/templates/loader.py
"""
from pydantic import BaseModel, RootModel, ValidationError, Field
from typing import Dict, List, Optional, Any

class MessageTemplatesConfig(RootModel):
    """Message templates configuration"""
    root: dict[str, str]

    def __iter__(self):
        return iter(self.root)

    def __getitem__(self, item):
        return self.root[item]

    def get(self, item, default=None):
        return self.root.get(item, default)

class WorkflowTasksConfig(BaseModel):
    """Workflow tasks configuration"""
    tasks: list

class PromptsConfig(BaseModel):
    """Prompts configuration"""
    prompts: dict

class PromptTemplate(BaseModel):
    """Individual prompt template"""
    template_id: str
    name: str
    description: Optional[str] = None
    template: str
    variables: List[str] = Field(default_factory=list)
    language: str = "en"
    category: Optional[str] = None
    tags: List[str] = Field(default_factory=list)

class SystemConfig(BaseModel):
    """System configuration"""
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")
    max_concurrent_workflows: int = Field(default=50, ge=1, le=1000)
    session_timeout_minutes: int = Field(default=30, ge=5, le=120)

__all__ = [
    'MessageTemplatesConfig', 'WorkflowTasksConfig', 'PromptsConfig',
    'PromptTemplate', 'SystemConfig'
]