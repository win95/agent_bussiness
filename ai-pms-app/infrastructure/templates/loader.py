# app/templates/loader.py
"""
Central loader for all YAML configuration templates.
Loads, validates, and caches templates at startup.
Provides easy access throughout the application.
"""

import logging
from pathlib import Path
import yaml
from pydantic import BaseModel, ValidationError

from pydantic import RootModel

class MessageTemplatesConfig(RootModel):
    root: dict[str, str]

    def __iter__(self):
        return iter(self.root)

    def __getitem__(self, item):
        return self.root[item]

    def get(self, item, default=None):
        return self.root.get(item, default)

logger = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).parent / "data"

class WorkflowTasksConfig(BaseModel):
    tasks: list

class PromptsConfig(BaseModel):
    prompts: dict

class TemplateLoader:
    """Singleton loader for all templates"""

    _loaded = False
    workflow_tasks: dict = {}
    prompts: dict = {}
    message_templates: dict = {"vi": {}, "en": {}}

    @classmethod
    def load_all(cls):
        if cls._loaded:
            return

        try:
            # Load workflow tasks
            tasks_path = TEMPLATE_DIR / "workflow_tasks.yaml"
            cls.workflow_tasks = yaml.safe_load(tasks_path.read_text(encoding="utf-8"))
            WorkflowTasksConfig(**cls.workflow_tasks)
            logger.info("Workflow tasks template loaded")
            
            # Load apartment-specific tasks
            apartment_tasks_path = TEMPLATE_DIR / "workflow_tasks_apartment.yaml"
            if apartment_tasks_path.exists():
                apartment_tasks = yaml.safe_load(apartment_tasks_path.read_text(encoding="utf-8"))
                # Merge apartment tasks with existing tasks
                cls.workflow_tasks["tasks"].extend(apartment_tasks.get("tasks", []))
                WorkflowTasksConfig(**cls.workflow_tasks)
                logger.info("Apartment workflow tasks loaded and merged")
            else:
                logger.warning("Apartment workflow tasks file not found")

            # Load prompts
            prompts_path = TEMPLATE_DIR / "prompts.yaml"
            cls.prompts = yaml.safe_load(prompts_path.read_text(encoding="utf-8"))
            PromptsConfig(**cls.prompts)
            logger.info("Prompts template loaded")

            # Load message templates (Vietnamese primary)
            vi_path = TEMPLATE_DIR / "message_templates.vi.yaml"
            cls.message_templates["vi"] = yaml.safe_load(vi_path.read_text(encoding="utf-8"))
            MessageTemplatesConfig(**cls.message_templates["vi"])
            logger.info("Vietnamese message templates loaded")

            # Optional English templates
            en_path = TEMPLATE_DIR / "message_templates.en.yaml"
            if en_path.exists():
                cls.message_templates["en"] = yaml.safe_load(en_path.read_text(encoding="utf-8"))
                MessageTemplatesConfig(**cls.message_templates["en"])
                logger.info("English message templates loaded")

            cls._loaded = True
            logger.info("All templates loaded and validated successfully")

        except ValidationError as e:
            logger.error(f"Template validation error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to load templates: {e}")
            raise

    @classmethod
    def get_task_config(cls, task_id: str) -> dict:
        cls.load_all()
        for task in cls.workflow_tasks.get("tasks", []):
            if task["task_id"] == task_id:
                return task
        raise ValueError(f"Task '{task_id}' not found in workflow_tasks.yaml")

    @classmethod
    def get_prompt(cls, prompt_key: str) -> dict:
        cls.load_all()
        if prompt_key not in cls.prompts.get("prompts", {}):
            raise ValueError(f"Prompt '{prompt_key}' not found")
        return cls.prompts["prompts"][prompt_key]

    @classmethod
    def get_message_template(cls, key: str, lang: str = "vi") -> str:
        cls.load_all()
        templates = cls.message_templates.get(lang, cls.message_templates["vi"])
        return templates.get(key, templates.get("default", "Message not available"))

    @classmethod
    def get_task_list_str(cls, with_chain: bool = False) -> str:
        """
        Trả về chuỗi danh sách task để đưa vào prompt LLM.
        Dùng trong dispatcher và analyze_flow.
        """
        cls.load_all()  # Đảm bảo đã load

        tasks = cls.workflow_tasks.get("tasks", [])

        lines = []
        for task in tasks:
            task_name = task["name"].get("en", task["task_id"])  # hoặc "vi"
            desc = task["description"].get("en", "")
            chain = f" → next: {task.get('chain_next', [])}" if with_chain else ""
            lines.append(f"- {task['task_id']}: {task_name} ({desc}){chain}")

        return "\n".join(lines)

# Global instance
template_loader = TemplateLoader()