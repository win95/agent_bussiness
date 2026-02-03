# app/workflows/dynamic/dispatcher.py
"""
Initial request analysis using LLM.
Selects the first task from workflow_tasks.yaml based on natural language input.
"""

from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from templates.loader import TemplateLoader
from typing import Literal, Dict
from core.langchain_compat import RunnableParallel, warn_if_unavailable

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from templates.loader import TemplateLoader
from typing import Literal, Dict
from core.langchain_compat import RunnableParallel, warn_if_unavailable
import os

# Configure LLM with fallback to simple mock
print("Using simple mock response for demonstration")
llm = None  # We'll handle this in the analysis function

class InitialAnalysis(BaseModel):
    selected_task_id: str
    action_params: Dict
    confidence: float

# Load prompt from YAML
prompt_config = TemplateLoader.get_prompt("initial_dispatcher")
task_list_str = TemplateLoader.get_task_list_str(with_chain=False)

formatted_system = prompt_config["system"].format(
    task_list=task_list_str,
    request_source=[],
    request_text=[]
)

prompt = ChatPromptTemplate.from_messages([
    ("system", formatted_system),
    ("human", prompt_config["human"])
])

chain = prompt | llm.with_structured_output(InitialAnalysis) if llm else None

async def analyze_initial_request(state: dict) -> dict:
    """Analyze initial natural language request and select the first task"""

    if chain is None:
        # Mock response for demonstration
        analysis_data = {
            "selected_task_id": "create_reservation", 
            "action_params": {"guest_name": "Test User", "room_type": "standard", "checkin": "2024-01-20"},
            "confidence": 0.9
        }
    else:
        # Real LLM analysis
        analysis = chain.invoke({
            "request_source": state["request_source"],
            "request_text": state["request_text"]
        })
        analysis_data = {
            "selected_task_id": analysis.selected_task_id,
            "action_params": analysis.action_params,
            "confidence": analysis.confidence
        }

    state["selected_task_id"] = analysis_data["selected_task_id"]
    state["action_params"] = analysis_data["action_params"]
    state["intent"] = analysis_data["selected_task_id"]
    state["workflow_status"] = "analyzed"
    state["messages"].append(f"Initial analysis: selected task {analysis_data['selected_task_id']}")
    return state

# Parallel execution - dynamically created based on state
async def create_parallel_runner(state):
    tasks = state["parallel_tasks"]
    runners = {}
    for task in tasks:
        runners[task["task_id"]] = lambda s=state, t=task["task_id"]: execute_task({**s, "selected_task_id": t})
    return RunnableParallel(**runners)