# app/workflows/dynamic/nodes.py
from tools.proteus_wrapper import AsyncProteusWrapper
from templates.loader import TemplateLoader
from tools.agent_status_tool import AgentStatusTool
from core.langchain_compat import SystemMessage
from workflows.base.nodes import notification_service
import uuid
from typing import List

wrapper = AsyncProteusWrapper()


async def get_ready_agents(group: str, role: str) -> List[int]:
    domain = [("groups.name", "=", f"{group}_{role}"), ("agent_status", "=", "ready"), ("active", "=", True)]
    ids = await wrapper.search("res.user", domain)
    return ids


async def analyze_node(state: dict) -> dict:
    from .dispatcher import analyze_request

    result = await analyze_request(state)

    state.update(result)
    state["messages"].append(SystemMessage(content=f"""
AI Dispatch Analysis:
Workflow: {result['selected_workflow']}
Confidence: {result['confidence']:.2f}
Reason: {result['reason']}
Keywords: {result['matched_keywords']}
    """))
    return state


async def find_ready_agent_node(state: dict) -> dict:
    if state["selected_workflow"] == "none":
        state["workflow_status"] = "no_match"
        state["messages"].append(SystemMessage(content="No matching workflow found. Escalating to front desk manager."))
        state["escalate_to_manager"] = True
        return state

    try:
        task_config = TemplateLoader.get_task_config(state["selected_workflow"])
        wf_def = {
            "assigned_group": task_config["agent_group"],
            "required_roles": ["agent"],
            "task_id": task_config["task_id"]
        }
    except ValueError:
        wf_def = None
    if not wf_def:
        state["workflow_status"] = "invalid"
        return state

    group = wf_def["assigned_group"]
    role = wf_def["required_roles"][0]  # Use primary role
    agent_tool = AgentStatusTool()
    ready_agents = await agent_tool.get_ready_agents(group=group, role=role)
    # ready_agents = await get_ready_agents(group=group, role=role)

    if ready_agents:
        agent_id = ready_agents[0]
        state["assigned_agent_id"] = agent_id
        state["assigned_group"] = group
        state["required_role"] = role
        state["status_agent"] = "ready"
        state["workflow_status"] = "agent_assigned"
        state["messages"].append(SystemMessage(content=f"Assigned to agent {agent_id} ({group} - {role})"))
    else:
        state["workflow_status"] = "pending"
        state["status_agent"] = "pending"
        state["escalate_to_manager"] = True
        state["messages"].append(SystemMessage(content=f"No ready agent in {group} ({role}). Workflow pending."))

    return state


async def create_sub_workflow_node(state: dict) -> dict:
    if state["workflow_status"] != "agent_assigned":
        return state

    # Dynamic import of target workflow app
    from importlib import import_module

    wf_name = state["selected_workflow"]
    try:
        wf_module = import_module(f"app.workflows.{wf_name}.graph")
        sub_app = wf_module.__getattribute__(f"{wf_name}_app")
    except (ImportError, AttributeError):
        state["workflow_status"] = "failed"
        state["messages"].append(SystemMessage(content=f"Failed to load workflow: {wf_name}"))
        return state

    sub_thread_id = f"{wf_name}_{uuid.uuid4().hex[:8]}"
    sub_config = {"configurable": {"thread_id": sub_thread_id}}

    # Copy relevant state
    initial_sub_state = {
        "messages": state["messages"][-5:],  # Last few messages for context
        "main_thread_id": state.get("main_thread_id"),
        "guest_language": state["guest_language"],
        "assigned_agent_id": state["assigned_agent_id"],
    }

    # Start sub-workflow
    for _ in sub_app.stream(initial_sub_state, sub_config):
        pass

    state["sub_thread_id"] = sub_thread_id
    state["workflow_status"] = "sub_workflow_started"
    state["messages"].append(SystemMessage(content=f"Started sub-workflow: {sub_thread_id} ({wf_name})"))

    return state


async def escalate_no_agent_node(state: dict) -> dict:
    # Notify manager via email + SMS
    await notification_service.send(
        state=state,
        event="escalation_to_manager",
        recipients=[{"type": "email", "contact": "manager@hotel.com"}, {"type": "sms", "contact": "+84912345678"}],
        extra_context={"recipient_name": "Manager", "urgency": "High"},
    )

    state["workflow_status"] = "pending_manager"
    return state
