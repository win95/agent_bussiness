"""
Tool Execution Engine for OpenAI v1 API
Executes hotel business tools with full workflow integration
"""

import json
import logging
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from uuid import uuid4

from models.api.openai_v1 import (
    ToolCall, FunctionCall, ChatMessage, OpenAIException, OpenAIError
)
from api.v1.tools.standalone import get_tools_registry
from workflows.dynamic.state import DynamicWorkflowState
from application.agents.neo4j_agent_manager import neo4j_agent_manager
from core.config import settings

logger = logging.getLogger(__name__)


class ToolExecutionEngine:
    """
    Tool execution engine with hotel workflow integration
    Executes business tools through existing hotel systems
    Maintains agent assignment and tracking
    """
    
    def __init__(self):
        self.tool_registry = get_tools_registry()
        self.agent_manager = neo4j_agent_manager
        self.logger = logger
    
    async def execute_tool_calls(
        self,
        tool_calls: List[ToolCall],
        parallel: bool = True,
        thread_id: Optional[str] = None,
        state: Optional[DynamicWorkflowState] = None
    ) -> Tuple[List[ChatMessage], Dict[str, Any]]:
        """
        Execute hotel business tools with full workflow integration
        
        Args:
            tool_calls: List of tool calls to execute
            parallel: Whether to execute in parallel
            thread_id: Workflow thread ID for context
            state: Current workflow state for context
            
        Returns:
            Tuple of tool result messages and execution metadata
        """
        
        if not tool_calls:
            return [], {}
        
        # Prepare execution context
        execution_context = self._prepare_execution_context(thread_id, state)
        
        # Assign agent for tool execution if available
        assigned_agent = await self._assign_agent_for_tools(
            tool_calls, thread_id, execution_context
        )
        
        tool_results = []
        execution_metadata = {
            "assigned_agent": assigned_agent,
            "tools_executed": [tc.function.name for tc in tool_calls],
            "execution_mode": "parallel" if parallel else "sequential",
            "start_time": asyncio.get_event_loop().time()
        }
        
        try:
            if parallel and len(tool_calls) > 1:
                # Execute tools in parallel
                tool_results = await self._execute_tools_parallel(
                    tool_calls, execution_context
                )
            else:
                # Execute tools sequentially
                tool_results = await self._execute_tools_sequential(
                    tool_calls, execution_context
                )
            
            # Process tool results into ChatMessage format
            result_messages = []
            for i, (tool_call, result) in enumerate(zip(tool_calls, tool_results)):
                success, result_data, error_msg = result
                
                if success:
                    result_message = ChatMessage(
                        role="tool",
                        content=json.dumps(result_data, separators=(',', ':')),
                        tool_call_id=tool_call.id
                    )
                else:
                    result_message = ChatMessage(
                        role="tool",
                        content=f"Error: {error_msg}",
                        tool_call_id=tool_call.id
                    )
                
                result_messages.append(result_message)
            
            execution_metadata["success_count"] = sum(1 for _, success, _ in tool_results if success)
            execution_metadata["failure_count"] = sum(1 for _, success, _ in tool_results if not success)
            execution_metadata["end_time"] = asyncio.get_event_loop().time()
            execution_metadata["duration"] = (
                execution_metadata["end_time"] - execution_metadata["start_time"]
            )
            
            return result_messages, execution_metadata
            
        except Exception as e:
            self.logger.error(f"Tool execution failed: {e}")
            
            # Return error messages for all tools
            error_messages = []
            for tool_call in tool_calls:
                error_message = ChatMessage(
                    role="tool",
                    content=f"Execution error: {str(e)}",
                    tool_call_id=tool_call.id
                )
                error_messages.append(error_message)
            
            execution_metadata["error"] = str(e)
            return error_messages, execution_metadata
    
    async def _execute_tools_parallel(
        self,
        tool_calls: List[ToolCall],
        context: Dict[str, Any]
    ) -> List[Tuple[bool, Dict[str, Any], Optional[str]]]:
        """Execute tools in parallel using asyncio.gather"""
        
        tasks = []
        for tool_call in tool_calls:
            task = self._execute_single_tool(tool_call, context)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append((False, {}, str(result)))
            else:
                processed_results.append(result)
        
        return processed_results
    
    async def _execute_tools_sequential(
        self,
        tool_calls: List[ToolCall],
        context: Dict[str, Any]
    ) -> List[Tuple[bool, Dict[str, Any], Optional[str]]]:
        """Execute tools sequentially"""
        
        results = []
        for tool_call in tool_calls:
            result = await self._execute_single_tool(tool_call, context)
            results.append(result)
            
            # If a tool fails in sequential mode, continue with others
            if not result[0]:  # success = False
                self.logger.warning(f"Tool {tool_call.function.name} failed: {result[2]}")
        
        return results
    
    async def _execute_single_tool(
        self,
        tool_call: ToolCall,
        context: Dict[str, Any]
    ) -> Tuple[bool, Dict[str, Any], Optional[str]]:
        """
        Execute a single tool call with hotel business logic
        
        Returns:
            Tuple[success, result_data, error_message]
        """
        
        try:
            func_name = tool_call.function.name
            arguments = tool_call.function.arguments
            
            # Parse arguments
            try:
                if isinstance(arguments, str):
                    args_dict = json.loads(arguments)
                else:
                    args_dict = arguments
            except json.JSONDecodeError:
                return False, {}, f"Invalid JSON in function arguments: {arguments}"
            
            self.logger.info(f"Executing tool: {func_name} with args: {args_dict}")
            
            # Execute tool through hotel tool registry
            tool_instance = self.tool_registry.get_tool(func_name)
            if not tool_instance:
                return False, {}, f"Tool '{func_name}' not found"
            
            # Add execution context to tool arguments
            args_dict.update(context)
            
            # Execute tool with hotel business logic
            if hasattr(tool_instance, 'execute'):
                # Direct execution
                result = await tool_instance.execute(args_dict)
            elif hasattr(tool_instance, '__call__'):
                # Callable tool
                result = await tool_instance(**args_dict)
            else:
                return False, {}, f"Tool '{func_name}' is not executable"
            
            # Log tool execution for analytics
            await self._log_tool_execution(func_name, args_dict, result, context)
            
            return True, result, None
            
        except Exception as e:
            self.logger.error(f"Tool execution error for {tool_call.function.name}: {e}")
            return False, {}, str(e)
    
    def _prepare_execution_context(
        self,
        thread_id: Optional[str],
        state: Optional[DynamicWorkflowState]
    ) -> Dict[str, Any]:
        """Prepare execution context with hotel business information"""
        
        context = {
            "thread_id": thread_id,
            "execution_timestamp": asyncio.get_event_loop().time(),
            "property_type": getattr(state, 'property_type', 'hotel') if state else 'hotel',
            "request_source": getattr(state, 'request_source', 'client') if state else 'client'
        }
        
        # Add agent context if available
        if state and hasattr(state, 'assigned_agent_id'):
            context["assigned_agent_id"] = state.assigned_agent_id
        
        return context
    
    async def _assign_agent_for_tools(
        self,
        tool_calls: List[ToolCall],
        thread_id: Optional[str],
        context: Dict[str, Any]
    ) -> Optional[str]:
        """Assign appropriate agent for tool execution"""
        
        try:
            # Determine agent group based on tools
            tool_names = [tc.function.name for tc in tool_calls]
            
            # Map tools to agent groups
            agent_group = self._determine_agent_group(tool_names)
            
            # Find available agent in group
            if agent_group:
                ready_agents = await self.agent_manager.find_ready_agents(
                    agent_group, limit=1
                )
                
                if ready_agents:
                    agent_info = ready_agents[0]
                    agent_id = agent_info.get('id')
                    
                    # Assign agent to task
                    await self.agent_manager.assign_agent_to_task(
                        agent_id, f"tool_execution_{thread_id}", "medium", context
                    )
                    
                    return agent_id
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Agent assignment failed: {e}")
            return None
    
    def _determine_agent_group(self, tool_names: List[str]) -> Optional[str]:
        """Determine appropriate agent group based on tools"""
        
        tool_group_mapping = {
            # Hotel operations
            "create_reservation": "reservations",
            "search_rooms": "reservations",
            "get_booking_details": "reservations",
            
            # Client management
            "get_client": "front_desk",
            "update_client": "front_desk",
            
            # Notifications
            "send_notification": "front_desk",
            
            # Apartment operations
            "search_apartments": "property_management",
            "apply_for_lease": "property_management",
            "get_lease_details": "property_management",
            "request_maintenance": "maintenance",
            
            # Analytics and management
            "get_property_occupancy": "management",
            "process_lease_renewal": "property_management"
        }
        
        # Find most common group
        groups = []
        for tool_name in tool_names:
            group = tool_group_mapping.get(tool_name)
            if group:
                groups.append(group)
        
        if not groups:
            return None
        
        # Return most frequent group
        from collections import Counter
        group_counts = Counter(groups)
        return group_counts.most_common(1)[0][0]
    
    async def _log_tool_execution(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Any,
        context: Dict[str, Any]
    ) -> None:
        """Log tool execution for analytics and audit"""
        
        try:
            log_data = {
                "tool_name": tool_name,
                "arguments": arguments,
                "result_summary": str(result)[:200] if result else "None",
                "context": context,
                "timestamp": asyncio.get_event_loop().time(),
                "success": True
            }
            
            self.logger.info(f"Tool execution logged: {tool_name}")
            
            # Could store in database or send to analytics service
            # For now, just log at info level
            
        except Exception as e:
            self.logger.warning(f"Failed to log tool execution: {e}")
    
    async def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get list of available hotel tools in OpenAI format"""
        
        try:
            tools = []
            
            # Get all tools from registry
            registered_tools = self.tool_registry.get_all_tools()
            
            for tool_name, tool_instance in registered_tools.items():
                if hasattr(tool_instance, 'get_openai_schema'):
                    schema = tool_instance.get_openai_schema()
                    tools.append(schema)
                else:
                    # Create basic schema for tools without explicit schema
                    tools.append({
                        "type": "function",
                        "function": {
                            "name": tool_name,
                            "description": getattr(tool_instance, '__doc__', f"Execute {tool_name}"),
                            "parameters": {
                                "type": "object",
                                "properties": {},
                                "required": []
                            }
                        }
                    })
            
            return tools
            
        except Exception as e:
            self.logger.error(f"Error getting available tools: {e}")
            return []
    
    def validate_tool_call(
        self,
        tool_call: ToolCall
    ) -> Tuple[bool, Optional[str]]:
        """Validate a single tool call against available tools"""
        
        try:
            func_name = tool_call.function.name
            
            # Check if tool exists
            tool_instance = self.tool_registry.get_tool(func_name)
            if not tool_instance:
                return False, f"Tool '{func_name}' not available"
            
            # Validate arguments
            arguments = tool_call.function.arguments
            if isinstance(arguments, str):
                try:
                    args_dict = json.loads(arguments)
                except json.JSONDecodeError:
                    return False, f"Invalid JSON in arguments"
            else:
                args_dict = arguments
            
            # Additional validation can be added here
            # For now, basic existence and JSON validation is sufficient
            
            return True, None
            
        except Exception as e:
            return False, f"Validation error: {str(e)}"