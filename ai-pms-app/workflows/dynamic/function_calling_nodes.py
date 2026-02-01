"""
Function Calling Workflow Nodes for OpenAI v1 API
Enhanced workflow nodes with hotel integration and function calling support
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

from workflows.dynamic.state import DynamicWorkflowState
from models.api.openai_v1 import (
    ChatCompletionRequest, ChatMessage, ToolCall, FunctionCall
)
from api.handlers.function_calling import FunctionCallingHandler
from api.handlers.tool_execution import ToolExecutionEngine
from api.handlers.result_processing import ConversationManager

logger = logging.getLogger(__name__)


async def analyze_function_calling_request(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    Enhanced analysis node for function calling
    Integrates with existing hotel workflow logic
    Determines if function calling should be used and prepares accordingly
    """
    
    try:
        logger.info(f"Analyzing function calling request for thread {state.get('thread_id')}")
        
        # Initialize function calling components
        function_handler = FunctionCallingHandler()
        conversation_manager = ConversationManager()
        
        # Extract conversation from state
        openai_v1_request = state.get('openai_v1_request')
        if not openai_v1_request:
            # Not an OpenAI v1 request, use standard flow
            state['function_calling_enabled'] = False
            state['function_calling_decision'] = "No OpenAI v1 request found"
            return state
        
        # Prepare conversation for analysis
        messages = openai_v1_request.get('messages', [])
        prepared_conversation, _ = conversation_manager.prepare_conversation_for_function_calling(
            messages, state.get('thread_id'), state
        )
        
        # Determine if function calling should be used
        should_use_tools, confidence, reasoning = await function_handler.should_use_function_calling(
            openai_v1_request, prepared_conversation, state
        )
        
        # Update state with function calling analysis
        state.update({
            'function_calling_enabled': should_use_tools,
            'function_calling_confidence': confidence,
            'function_calling_reasoning': reasoning,
            'prepared_conversation': prepared_conversation,
            'workflow_status': 'function_calling_analysis_complete'
        })
        
        logger.info(f"Function calling decision: {should_use_tools} (confidence: {confidence:.2f})")
        
        # Generate tool calls if needed
        if should_use_tools:
            try:
                tool_calls = await function_handler.generate_tool_calls(
                    openai_v1_request, prepared_conversation, state
                )
                state['pending_tool_calls'] = tool_calls
                state['tool_call_generation_status'] = 'success'
                logger.info(f"Generated {len(tool_calls)} tool calls")
            except Exception as e:
                logger.error(f"Tool call generation failed: {e}")
                state['pending_tool_calls'] = []
                state['tool_call_generation_status'] = f'failed: {str(e)}'
        else:
            state['pending_tool_calls'] = []
            state['tool_call_generation_status'] = 'not_needed'
        
        return state
        
    except Exception as e:
        logger.error(f"Function calling analysis failed: {e}")
        state.update({
            'function_calling_enabled': False,
            'function_calling_error': str(e),
            'workflow_status': 'function_calling_analysis_failed'
        })
        return state


async def execute_hotel_function_calls(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    Execute function calls within hotel workflow context
    Preserves all hotel business logic and validation
    Integrates with existing hotel agent system
    """
    
    try:
        logger.info(f"Executing hotel function calls for thread {state.get('thread_id')}")
        
        # Initialize execution components
        tool_engine = ToolExecutionEngine()
        conversation_manager = ConversationManager()
        
        tool_calls = state.get('pending_tool_calls', [])
        if not tool_calls:
            logger.warning("No tool calls to execute")
            state.update({
                'function_calling_results': [],
                'function_calling_metadata': {'no_calls': True},
                'workflow_status': 'function_calling_complete'
            })
            return state
        
        # Get execution context
        thread_id = state.get('thread_id')
        parallel_tool_calls = state.get('openai_v1_request', {}).get('parallel_tool_calls', True)
        
        # Execute tools through hotel system
        tool_result_messages, execution_metadata = await tool_engine.execute_tool_calls(
            tool_calls, 
            parallel=parallel_tool_calls,
            thread_id=thread_id,
            state=state
        )
        
        # Integrate results into conversation
        conversation = state.get('prepared_conversation', [])
        updated_conversation, integration_metadata = conversation_manager.integrate_tool_results(
            conversation, tool_calls, tool_result_messages, thread_id, state
        )
        
        # Update state with execution results
        state.update({
            'executed_tool_calls': tool_calls,
            'tool_result_messages': tool_result_messages,
            'updated_conversation': updated_conversation,
            'function_calling_metadata': {
                **execution_metadata,
                **integration_metadata,
                'execution_timestamp': datetime.utcnow().isoformat()
            },
            'assigned_agent': execution_metadata.get('assigned_agent'),
            'workflow_status': 'function_calling_complete'
        })
        
        logger.info(f"Function calls executed successfully: {execution_metadata.get('success_count', 0)}/{len(tool_calls)}")
        
        return state
        
    except Exception as e:
        logger.error(f"Function call execution failed: {e}")
        state.update({
            'function_calling_error': str(e),
            'function_calling_metadata': {
                'execution_failed': True,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            },
            'workflow_status': 'function_calling_execution_failed'
        })
        return state


async def generate_function_calling_response(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    Generate final response after function calling
    Integrates tool results with hotel business context
    """
    
    try:
        logger.info(f"Generating function calling response for thread {state.get('thread_id')}")
        
        conversation_manager = ConversationManager()
        
        # Get conversation and results
        conversation = state.get('updated_conversation', [])
        tool_results = state.get('tool_result_messages', [])
        execution_metadata = state.get('function_calling_metadata', {})
        
        # Generate assistant response with tool results
        if tool_results:
            # Create analysis of tool execution
            tool_summary = execution_metadata.get('tool_summary', {})
            successful_tools = tool_summary.get('successful_tools', 0)
            total_tools = tool_summary.get('total_tools', 0)
            
            if successful_tools == total_tools and total_tools > 0:
                # All tools executed successfully
                result_message = f"I've successfully executed {total_tools} hotel operation{'s' if total_tools > 1 else ''}."
            elif successful_tools > 0:
                # Partial success
                failed_tools = total_tools - successful_tools
                result_message = f"I've executed {successful_tools} of {total_tools} operations successfully. {failed_tools} operation{'s' if failed_tools > 1 else ''} had issues."
            else:
                # All tools failed
                result_message = "I encountered issues executing the requested operations. Please try again or contact support."
            
            # Merge tool results into assistant message
            assistant_message = conversation_manager.merge_tool_results_with_response(
                result_message, state.get('executed_tool_calls', []), tool_results
            )
        else:
            # No tool results
            assistant_message = ChatMessage(
                role="assistant",
                content="I've analyzed your request but no specific actions were needed."
            )
        
        # Add final assistant message to conversation
        conversation.append(assistant_message)
        
        # Calculate usage information
        from api.streaming.chat_chunks import StreamingManager
        streaming_manager = StreamingManager()
        
        prompt_text = state.get('request_text', '')
        prompt_tokens = streaming_manager.estimate_tokens_from_text(prompt_text)
        
        assistant_content = assistant_message.content or ''
        completion_tokens = streaming_manager.estimate_tokens_from_text(assistant_content)
        
        tool_calls = state.get('executed_tool_calls', [])
        tool_tokens = streaming_manager.estimate_tokens_from_tools(tool_calls)
        
        usage = streaming_manager.create_detailed_usage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens + tool_tokens
        )
        
        # Update state with final response
        state.update({
            'result_message': assistant_message.content,
            'final_conversation': conversation,
            'function_calling_complete': True,
            'usage_metadata': usage,
            'workflow_status': 'completed',
            'processing_time': execution_metadata.get('duration', 0),
            'conversion_stage': 'function_calling_response'
        })
        
        logger.info(f"Function calling response generated successfully")
        
        return state
        
    except Exception as e:
        logger.error(f"Function calling response generation failed: {e}")
        state.update({
            'function_calling_error': str(e),
            'result_message': "I encountered an error processing your request. Please try again.",
            'workflow_status': 'function_calling_response_failed'
        })
        return state


async def route_to_function_calling_flow(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    Route request to appropriate function calling flow
    Integrates with existing hotel workflow routing logic
    """
    
    try:
        logger.info(f"Routing to function calling flow for thread {state.get('thread_id')}")
        
        # Check if this is an OpenAI v1 request
        openai_v1_request = state.get('openai_v1_request')
        if not openai_v1_request:
            logger.info("Not an OpenAI v1 request, using standard hotel workflow")
            state['routing_decision'] = 'standard_workflow'
            return state
        
        # Check for function calling requirements
        has_tools = bool(openai_v1_request.get('tools'))
        tool_choice = openai_v1_request.get('tool_choice', 'auto')
        
        if tool_choice == 'none' or (tool_choice == 'auto' and not has_tools):
            logger.info("Tool calling disabled by request parameters")
            state.update({
                'routing_decision': 'no_function_calling',
                'function_calling_enabled': False,
                'workflow_status': 'routing_complete'
            })
            return state
        
        # Route to function calling flow
        state.update({
            'routing_decision': 'function_calling_flow',
            'function_calling_enabled': True,
            'workflow_status': 'function_calling_routed'
        })
        
        logger.info("Routed to function calling flow")
        return state
        
    except Exception as e:
        logger.error(f"Function calling routing failed: {e}")
        state.update({
            'routing_error': str(e),
            'routing_decision': 'routing_failed',
            'workflow_status': 'routing_failed'
        })
        return state


async def validate_function_calling_request(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """
    Validate function calling request parameters
    Ensures compatibility with hotel business rules
    """
    
    try:
        logger.info(f"Validating function calling request for thread {state.get('thread_id')}")
        
        openai_v1_request = state.get('openai_v1_request')
        if not openai_v1_request:
            state['validation_status'] = 'no_request_to_validate'
            return state
        
        validation_results = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Validate tools if provided
        tools = openai_v1_request.get('tools')
        if tools:
            from api.handlers.tool_execution import ToolExecutionEngine
            tool_engine = ToolExecutionEngine()
            
            for tool in tools:
                if tool.function:
                    func_name = tool.function.name
                    # Create dummy tool call for validation
                    from models.api.openai_v1 import ToolCall, FunctionCall
                    dummy_tool_call = ToolCall(
                        id="validation_test",
                        function=FunctionCall(
                            name=func_name,
                            arguments="{}"
                        )
                    )
                    
                    is_valid, error_msg = tool_engine.validate_tool_call(dummy_tool_call)
                    if not is_valid:
                        validation_results['errors'].append(f"Tool {func_name}: {error_msg}")
                        validation_results['is_valid'] = False
        
        # Validate tool_choice
        tool_choice = openai_v1_request.get('tool_choice')
        if tool_choice and tool_choice not in ['none', 'auto', 'required']:
            if isinstance(tool_choice, dict):
                # Validate tool choice object
                tool_choice_type = tool_choice.get('type')
                if tool_choice_type == 'function':
                    func_name = tool_choice.get('function', {}).get('name')
                    if tools:
                        tool_names = [t.function.name for t in tools if t.function]
                        if func_name not in tool_names:
                            validation_results['errors'].append(f"Tool choice function '{func_name}' not in available tools")
                            validation_results['is_valid'] = False
            else:
                validation_results['errors'].append(f"Invalid tool_choice: {tool_choice}")
                validation_results['is_valid'] = False
        
        # Validate parallel_tool_calls
        parallel_tool_calls = openai_v1_request.get('parallel_tool_calls', True)
        if not isinstance(parallel_tool_calls, bool):
            validation_results['errors'].append("parallel_tool_calls must be boolean")
            validation_results['is_valid'] = False
        
        # Update state with validation results
        state.update({
            'validation_status': 'complete',
            'validation_results': validation_results,
            'function_calling_valid': validation_results['is_valid'],
            'workflow_status': 'validation_complete' if validation_results['is_valid'] else 'validation_failed'
        })
        
        if validation_results['is_valid']:
            logger.info("Function calling request validation passed")
        else:
            logger.warning(f"Function calling request validation failed: {validation_results['errors']}")
        
        return state
        
    except Exception as e:
        logger.error(f"Function calling validation failed: {e}")
        state.update({
            'validation_error': str(e),
            'function_calling_valid': False,
            'workflow_status': 'validation_error'
        })
        return state


# Export function calling nodes
FUNCTION_CALLING_NODES = {
    'analyze_function_calling_request': analyze_function_calling_request,
    'execute_hotel_function_calls': execute_hotel_function_calls,
    'generate_function_calling_response': generate_function_calling_response,
    'route_to_function_calling_flow': route_to_function_calling_flow,
    'validate_function_calling_request': validate_function_calling_request
}


def get_function_calling_node_info():
    """Get information about available function calling nodes"""
    return {
        'nodes': list(FUNCTION_CALLING_NODES.keys()),
        'description': 'Function calling workflow nodes for OpenAI v1 API with hotel integration',
        'features': [
            'Hotel workflow integration',
            'Tool execution through hotel business logic',
            'Agent assignment and tracking',
            'Parallel tool call support',
            'Comprehensive error handling',
            'Conversation management'
        ]
    }