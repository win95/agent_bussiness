# app/api/routes/dynamic.py
"""
Dynamic API routes - Single entry point for all natural language requests.
Handles workflow creation, execution, and resumption for pending human input.
All responses are in English for consistency.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from uuid import uuid4

from app.application.workflows.dynamic.graph import dynamic_app
from app.infrastructure.business_tools.tool_registry import tool_registry
# agent_manager removed - using Neo4j agent_manager
# from app.agents.agent_manager import agent_manager

router = APIRouter()


class DynamicRequest(BaseModel):
    """
    Request model for natural language input
    """
    request_text: str
    request_source: str = "client"  # "client" or "employee"
    thread_id: Optional[str] = None  # Provide to resume existing workflow
    guest_language: str = "vi"
    additional_params: Optional[Dict[str, Any]] = None


class ResumeRequest(BaseModel):
    """
    Request model for resuming a pending workflow with human input
    """
    human_input: Dict[str, Any]


@router.post("/dynamic/request")
async def dynamic_request(request: DynamicRequest):
    """
    Main endpoint for processing natural language requests.
    Creates a new workflow thread or resumes an existing one.
    """
    # Generate new thread_id if not provided
    thread_id = request.thread_id or str(uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    # Initial state for new workflow
    initial_state = {
        "request_text": request.request_text,
        "request_source": request.request_source,
        "guest_language": request.guest_language,
        "action_params": request.additional_params or {},
        "messages": [f"Request received from {request.request_source}: {request.request_text}"],
        "workflow_status": "received",
        "thread_id": thread_id
    }

    try:
        # Stream the workflow execution
        async for output in dynamic_app.astream(initial_state, config):
            pass  # Processing happens in the graph

        # Get final state after execution
        final_state = dynamic_app.get_state(config).value

        response = {
            "thread_id": thread_id,
            "status": final_state.get("workflow_status", "unknown"),
            "result_message": final_state.get("result_message"),
            "assigned_agent": final_state.get("assigned_agent_name"),
            "messages": final_state.get("messages", [])
        }

        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")


@router.post("/dynamic/resume/{thread_id}")
async def resume_workflow(thread_id: str, request: ResumeRequest):
    """
    Resume a workflow that is in pending_human state.
    Provides human input to continue processing.
    """
    config = {"configurable": {"thread_id": thread_id}}

    # Check if thread exists
    current_state = dynamic_app.get_state(config)
    if not current_state.value:
        raise HTTPException(status_code=404, detail="Workflow thread not found")

    if current_state.value.get("workflow_status") != "pending_human":
        raise HTTPException(status_code=400, detail="Workflow is not pending human input")

    # Update state with human input
    updated_state = current_state.value.copy()
    updated_state.update(request.human_input)
    updated_state["pending_human"] = False
    updated_state["workflow_status"] = "resumed"
    updated_state["messages"].append(f"Human input received: {request.human_input}")

    # Update the checkpoint
    dynamic_app.update_state(config, updated_state)

    # Continue execution
    try:
        async for output in dynamic_app.astream(None, config):
            pass

        final_state = dynamic_app.get_state(config).value

        return {
            "thread_id": thread_id,
            "status": final_state.get("workflow_status"),
            "result_message": final_state.get("result_message"),
            "messages": final_state.get("messages", [])
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow resume failed: {str(e)}")


@router.get("/debug/thread/{thread_id}")
async def debug_thread(thread_id: str):
    """
    Debug endpoint - View current state of a workflow thread
    Only for development/testing
    """
    config = {"configurable": {"thread_id": thread_id}}
    state = dynamic_app.get_state(config)

    if not state.value:
        raise HTTPException(status_code=404, detail="Thread not found")

    return {
        "thread_id": thread_id,
        "state": state.value
    }