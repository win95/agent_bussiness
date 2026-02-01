"""
Tool Result Processing and Conversation Integration for OpenAI v1 API
Manages conversation history and integrates tool results properly
"""

import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from uuid import uuid4

from models.api.openai_v1 import (
    ChatMessage, ToolCall, FunctionCall
)
from workflows.dynamic.state import DynamicWorkflowState

logger = logging.getLogger(__name__)


class ConversationManager:
    """
    Manages conversation history and tool result integration
    Maintains proper message sequence for OpenAI compliance
    with hotel workflow context preservation
    """
    
    def __init__(self):
        self.logger = logger
    
    def integrate_tool_results(
        self,
        conversation: List[ChatMessage],
        tool_calls: List[ToolCall],
        tool_results: List[ChatMessage],
        thread_id: Optional[str] = None,
        state: Optional[DynamicWorkflowState] = None
    ) -> Tuple[List[ChatMessage], Dict[str, Any]]:
        """
        Integrate tool results into conversation history
        Maintains proper message sequence for OpenAI compliance
        
        Returns:
            Tuple of updated conversation and integration metadata
        """
        
        try:
            updated_conversation = conversation.copy()
            integration_metadata = {
                "tools_called": len(tool_calls),
                "tool_results_processed": len(tool_results),
                "thread_id": thread_id,
                "integration_timestamp": self._get_timestamp()
            }
            
            # Add assistant message with tool calls
            if tool_calls:
                assistant_message = ChatMessage(
                    role="assistant",
                    content=None,  # Tool calls should have null content
                    tool_calls=tool_calls
                )
                updated_conversation.append(assistant_message)
                integration_metadata["assistant_message_added"] = True
            
            # Add tool result messages
            for tool_result in tool_results:
                updated_conversation.append(tool_result)
            
            # Validate conversation structure
            validation_result = self._validate_conversation_structure(updated_conversation)
            integration_metadata.update(validation_result)
            
            # Extract tool execution summary
            tool_summary = self._extract_tool_summary(tool_calls, tool_results)
            integration_metadata["tool_summary"] = tool_summary
            
            self.logger.info(f"Integrated {len(tool_calls)} tool results into conversation")
            
            return updated_conversation, integration_metadata
            
        except Exception as e:
            self.logger.error(f"Tool result integration failed: {e}")
            return conversation, {"error": str(e)}
    
    def prepare_conversation_for_function_calling(
        self,
        request_messages: List[ChatMessage],
        thread_id: Optional[str] = None,
        state: Optional[DynamicWorkflowState] = None
    ) -> Tuple[List[ChatMessage], Dict[str, Any]]:
        """
        Prepare conversation for function calling analysis
        Ensures proper format and context preservation
        """
        
        try:
            # Clean and validate messages
            cleaned_messages = []
            
            for msg in request_messages:
                # Validate message structure
                if not self._validate_message(msg):
                    self.logger.warning(f"Invalid message skipped: {msg}")
                    continue
                
                # Ensure proper content formatting
                if msg.role == "tool" and not msg.tool_call_id:
                    self.logger.warning(f"Tool message missing tool_call_id: {msg}")
                    continue
                
                cleaned_messages.append(msg)
            
            # Add context information if needed
            context_metadata = {
                "message_count": len(cleaned_messages),
                "has_system_messages": any(m.role == "system" for m in cleaned_messages),
                "has_tool_messages": any(m.role == "tool" for m in cleaned_messages),
                "thread_id": thread_id
            }
            
            # Add hotel-specific context if state is available
            if state:
                context_metadata.update({
                    "property_type": getattr(state, 'property_type', 'hotel'),
                    "request_source": getattr(state, 'request_source', 'client'),
                    "assigned_agent": getattr(state, 'assigned_agent_name', None),
                    "workflow_status": getattr(state, 'workflow_status', None)
                })
            
            return cleaned_messages, context_metadata
            
        except Exception as e:
            self.logger.error(f"Conversation preparation failed: {e}")
            return request_messages, {"error": str(e)}
    
    def extract_conversation_context(
        self,
        conversation: List[ChatMessage],
        max_context_length: int = 10
    ) -> Dict[str, Any]:
        """
        Extract relevant context from conversation history
        Used for LLM analysis and tool decision making
        """
        
        try:
            if not conversation:
                return {"has_context": False}
            
            # Get recent messages
            recent_messages = conversation[-max_context_length:]
            
            context = {
                "message_count": len(recent_messages),
                "last_user_message": None,
                "last_assistant_message": None,
                "recent_tool_calls": [],
                "conversation_summary": ""
            }
            
            # Find last user and assistant messages
            for msg in reversed(recent_messages):
                if msg.role == "user" and not context["last_user_message"]:
                    context["last_user_message"] = msg.content
                elif msg.role == "assistant" and not context["last_assistant_message"]:
                    context["last_assistant_message"] = msg.content or ""
                    if msg.tool_calls:
                        context["recent_tool_calls"] = msg.tool_calls
            
            # Generate conversation summary
            context["conversation_summary"] = self._generate_conversation_summary(recent_messages)
            
            return context
            
        except Exception as e:
            self.logger.error(f"Context extraction failed: {e}")
            return {"error": str(e)}
    
    def merge_tool_results_with_response(
        self,
        assistant_response: str,
        tool_calls: List[ToolCall],
        tool_results: List[ChatMessage]
    ) -> ChatMessage:
        """
        Merge assistant response with tool results into final message
        Used when assistant needs to provide analysis alongside tool results
        """
        
        try:
            # Format tool results for display
            tool_results_text = ""
            if tool_results:
                tool_results_text = "\n\n".join([
                    f"Tool Result ({i+1}): {result.content or 'No content'}"
                    for i, result in enumerate(tool_results)
                ])
            
            # Combine assistant response with tool results
            if assistant_response and tool_results_text:
                combined_content = f"{assistant_response}\n\n{tool_results_text}"
            elif assistant_response:
                combined_content = assistant_response
            elif tool_results_text:
                combined_content = f"I've executed the requested tools:\n\n{tool_results_text}"
            else:
                combined_content = "I've processed your request."
            
            return ChatMessage(
                role="assistant",
                content=combined_content
            )
            
        except Exception as e:
            self.logger.error(f"Result merging failed: {e}")
            return ChatMessage(
                role="assistant",
                content="I encountered an error processing the tool results."
            )
    
    def _validate_conversation_structure(
        self,
        conversation: List[ChatMessage]
    ) -> Dict[str, Any]:
        """Validate conversation structure and return validation results"""
        
        validation_results = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        try:
            # Check message sequence
            role_sequence = [msg.role for msg in conversation]
            
            # Tool messages should follow assistant messages with tool_calls
            for i, msg in enumerate(conversation):
                if msg.role == "tool":
                    # Find previous assistant message
                    prev_assistant_index = None
                    for j in range(i-1, -1, -1):
                        if conversation[j].role == "assistant":
                            prev_assistant_index = j
                            break
                    
                    if prev_assistant_index is None:
                        validation_results["errors"].append(
                            f"Tool message at position {i} without preceding assistant message"
                        )
                        validation_results["is_valid"] = False
                    elif not conversation[prev_assistant_index].tool_calls:
                        validation_results["errors"].append(
                            f"Tool message at position {i} without tool calls in preceding assistant message"
                        )
                        validation_results["is_valid"] = False
                elif msg.role == "assistant" and msg.tool_calls:
                    # Check if all tool calls have corresponding results
                    tool_call_ids = [tc.id for tc in msg.tool_calls]
                    
                    for j in range(i+1, len(conversation)):
                        if conversation[j].role == "tool" and conversation[j].tool_call_id in tool_call_ids:
                            tool_call_ids.remove(conversation[j].tool_call_id)
                    
                    if tool_call_ids:
                        validation_results["warnings"].append(
                            f"Tool calls {tool_call_ids} without corresponding results"
                        )
            
            # Check for proper role usage
            valid_roles = {"system", "user", "assistant", "function", "tool"}
            for i, msg in enumerate(conversation):
                if msg.role not in valid_roles:
                    validation_results["errors"].append(
                        f"Invalid role '{msg.role}' at position {i}"
                    )
                    validation_results["is_valid"] = False
            
            validation_results["message_count"] = len(conversation)
            validation_results["role_sequence"] = role_sequence
            
        except Exception as e:
            validation_results["errors"].append(f"Validation error: {str(e)}")
            validation_results["is_valid"] = False
        
        return validation_results
    
    def _validate_message(self, message: ChatMessage) -> bool:
        """Validate individual message structure"""
        
        if not hasattr(message, 'role') or not message.role:
            return False
        
        # Role-specific validation
        if message.role == "tool":
            return hasattr(message, 'tool_call_id') and message.tool_call_id is not None
        
        if message.role in ["user", "assistant", "system"]:
            return hasattr(message, 'content') and message.content is not None
        
        if message.role == "function":
            return hasattr(message, 'content') and message.content is not None
        
        return True
    
    def _extract_tool_summary(
        self,
        tool_calls: List[ToolCall],
        tool_results: List[ChatMessage]
    ) -> Dict[str, Any]:
        """Extract summary of tool execution"""
        
        summary = {
            "total_tools": len(tool_calls),
            "successful_tools": 0,
            "failed_tools": 0,
            "tools_executed": [],
            "errors": []
        }
        
        for i, (tool_call, result) in enumerate(zip(tool_calls, tool_results)):
            tool_name = tool_call.function.name
            summary["tools_executed"].append({
                "index": i,
                "name": tool_name,
                "call_id": tool_call.id,
                "success": "success" in result.content.lower() if result.content else False
            })
            
            if "error" in result.content.lower() or "failed" in result.content.lower():
                summary["failed_tools"] += 1
                summary["errors"].append({
                    "tool": tool_name,
                    "call_id": tool_call.id,
                    "error": result.content
                })
            else:
                summary["successful_tools"] += 1
        
        return summary
    
    def _generate_conversation_summary(
        self,
        messages: List[ChatMessage]
    ) -> str:
        """Generate summary of conversation for context"""
        
        if not messages:
            return "No conversation history"
        
        # Extract key points
        user_requests = []
        tool_operations = []
        
        for msg in messages:
            if msg.role == "user" and msg.content:
                user_requests.append(msg.content[:100])  # Truncate long messages
            elif msg.role == "assistant" and msg.tool_calls:
                tool_operations.extend([tc.function.name for tc in msg.tool_calls])
        
        summary_parts = []
        if user_requests:
            summary_parts.append(f"User requests: {len(user_requests)}")
        if tool_operations:
            summary_parts.append(f"Tools used: {', '.join(set(tool_operations))}")
        
        return " | ".join(summary_parts) if summary_parts else "Basic conversation"
    
    def _get_timestamp(self) -> str:
        """Get current timestamp string"""
        import datetime
        return datetime.datetime.now().isoformat()
    
    def create_assistant_message_with_tools(
        self,
        content: Optional[str],
        tool_calls: List[ToolCall]
    ) -> ChatMessage:
        """Create assistant message with tool calls"""
        
        return ChatMessage(
            role="assistant",
            content=content,
            tool_calls=tool_calls
        )
    
    def create_tool_result_message(
        self,
        tool_call: ToolCall,
        result_data: Dict[str, Any],
        success: bool = True,
        error_message: Optional[str] = None
    ) -> ChatMessage:
        """Create tool result message"""
        
        if success:
            content = json.dumps(result_data, separators=(',', ':'))
        else:
            content = error_message or "Tool execution failed"
        
        return ChatMessage(
            role="tool",
            content=content,
            tool_call_id=tool_call.id
        )