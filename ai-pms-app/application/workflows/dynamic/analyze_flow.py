# app/workflows/dynamic/analyze_flow.py
"""
Flow analysis after each task execution.
Uses LLM to decide next step: continue, switch, parallel, stop, or pending_human.
"""

from core.langchain_compat import ChatPromptTemplate
from pydantic import BaseModel, Field
from typing import Literal, List
from typing import Literal
from templates.loader import TemplateLoader
import logging

logger = logging.getLogger(__name__)

# Use dynamic LLM from dispatcher instead of hardcoded ChatOllama
try:
    from workflows.dynamic.dispatcher import get_llm

    llm = get_llm()
except ImportError:
    # Fallback to ChatOllama if dispatcher not available
    from langchain_ollama import ChatOllama

    llm = ChatOllama(model="llama3", temperature=0.1)
    logger.warning("Using fallback ChatOllama - dispatcher not available")


class FlowDecision(BaseModel):
    decision: Literal["continue", "switch", "parallel", "stop", "pending_human"]
    next_task_id: str = ""
    parallel_tasks: List[str] = Field(default_factory=list)
    reason: str


prompt_config = TemplateLoader.get_prompt("flow_analyzer")

prompt = ChatPromptTemplate.from_messages([("system", prompt_config["system"]), ("human", prompt_config["human"])])

chain = prompt | llm.with_structured_output(FlowDecision)


async def analyze_flow(state: dict) -> dict:
    """Analyze completed tasks and decide next action"""

    executed_history = (
        "\n".join([f"- {t['task_id']}: {t.get('status', 'unknown')}" for t in state.get("executed_tasks", [])])
        or "No tasks executed yet"
    )

    state_summary = (
        f"Current status: {state.get('workflow_status')} | Last result: {state.get('result_message', 'N/A')}"
    )

    task_list = TemplateLoader.get_task_list_str(with_chain=True)

    decision = chain.invoke(
        {"executed_history": executed_history, "state_summary": state_summary, "task_list": task_list}
    )
    logger.info(f"[FLOW DECISION] {decision.decision} - Reason: {decision.reason}")
    state["flow_decision"] = decision.decision
    state["next_task_id"] = decision.next_task_id
    state["parallel_tasks"] = decision.parallel_tasks
    state["decision_reason"] = decision.reason

    if decision.decision == "pending_human":
        state["pending_human"] = True
        state["workflow_status"] = "pending_human"

    state["messages"].append(f"[FLOW] Decision: {decision.decision} - {decision.reason}")

    return state
