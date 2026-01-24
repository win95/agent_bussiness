# app/workflows/dynamic/execute_task.py
"""
Task execution node - calls the appropriate business tool action
"""

from tools.tool_registry import tool_registry
from templates.loader import TemplateLoader
from .langsmith_integration import trace_node_execution
import logging
logger = logging.getLogger(__name__)

@trace_node_execution("execute_task")
@trace_node_execution("execute_task")
async def execute_task(state: dict) -> dict:
    """Execute the current task using business tools"""

    task_id = state["selected_task_id"]
    task_config = TemplateLoader.get_task_config(task_id)

    action_name = task_config["action"]
    logger.info(f"[TASK START] {task_id} - Agent: {state.get('assigned_agent_name')}")
    # Auto assign agent if configured
    if task_config.get("auto_assign_agent", False):
        # Import inside function to avoid circular import
        from business_tools.agent_tool import AgentTool
        agent_tool = AgentTool()
        await agent_tool.assign(task_config, state)

    # Call the action from business tool
    tool_name = task_config.get("primary_tool", "reservation_tool")  # configurable per task
    tool = tool_registry.get(tool_name)

    action_func = getattr(tool, action_name, None)
    if not action_func:
        state["messages"].append(f"[ERROR] Action {action_name} not found in {tool_name}")
        state["workflow_status"] = "failed"
        return state

    try:
        result = await action_func(state["action_params"], state)
        state.update(result)
        state["workflow_status"] = "task_completed"
    except Exception as e:
        state["messages"].append(f"[TASK ERROR] {str(e)}")
        state["workflow_status"] = "task_failed"

    return state