# app/workflows/dynamic/validate.py
"""
Validation node - runs before task execution
Checks required params, permissions, and business rules
"""

from app.infrastructure.templates.loader import TemplateLoader

async def validate_node(state: dict) -> dict:
    """Validate before executing the selected task"""

    task_id = state["selected_task_id"]
    task_config = TemplateLoader.get_task_config(task_id)

    errors = []

    # Check required params
    for param in task_config.get("params", []):
        if param.get("required") and param["name"] not in state["action_params"]:
            errors.append(f"Missing required parameter: {param['name']}")

    # Check permission if from employee
    if state["request_source"] == "employee":
        required_perms = task_config.get("required_permissions", [])
        employee_perms = state.get("permissions", [])
        missing = [p for p in required_perms if p not in employee_perms]
        if missing:
            errors.append(f"Missing permissions: {', '.join(missing)}")

    if errors:
        state["validation_status"] = "invalid"
        state["validation_errors"] = errors
        state["pending_human"] = True
        state["pending_reason"] = "Missing information or permissions"
        state["messages"].append(f"[VALIDATION FAILED] {'; '.join(errors)}")
    else:
        state["validation_status"] = "valid"
        state["messages"].append("[VALIDATION PASSED] Ready to execute")

    return state