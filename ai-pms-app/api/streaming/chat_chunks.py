"""
Enhanced Streaming Support for OpenAI v1 API
Handles streaming of chat completions and function calls
"""

import json
import time
import asyncio
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
from uuid import uuid4

from models.api.openai_v1 import (
    ChatCompletionChunk, ToolCall, FunctionCall, ChatMessage,
    ChatCompletionUsage, PromptTokensDetails, CompletionTokensDetails
)

logger = logging.getLogger(__name__)


class StreamingManager:
    """
    Enhanced streaming manager for OpenAI v1 API
    Handles streaming of content and tool calls with proper chunk format
    """
    
    def __init__(self):
        self.logger = logger
    
    async def stream_function_calling_response(
        self,
        tool_calls: List[ToolCall],
        request_id: Optional[str] = None,
        model: str = "pms-agent",
        system_fingerprint: Optional[str] = None,
        service_tier: str = "default"
    ) -> AsyncGenerator[str, None]:
        """
        Stream function calls in OpenAI-compatible format
        
        Args:
            tool_calls: List of tool calls to stream
            request_id: Request ID for consistency
            model: Model name
            system_fingerprint: System fingerprint
            service_tier: Service tier
            
        Yields:
            Server-sent event formatted chunks
        """
        
        try:
            request_id = request_id or f"chatcmpl-{uuid4().hex}"
            created_time = int(time.time())
            
            # Stream tool call initiation
            for i, tool_call in enumerate(tool_calls):
                initiation_chunk = ChatCompletionChunk(
                    id=request_id,
                    created=created_time,
                    model=model,
                    choices=[{
                        "index": 0,
                        "delta": {
                            "tool_calls": [{
                                "index": i,
                                "id": tool_call.id,
                                "type": "function",
                                "function": {
                                    "name": tool_call.function.name,
                                    "arguments": ""  # Start with empty arguments
                                }
                            }]
                        },
                        "finish_reason": None
                    }],
                    system_fingerprint=system_fingerprint,
                    service_tier=service_tier
                )
                
                yield f"data: {initiation_chunk.model_dump_json()}\n\n"
                
                # Stream function arguments progressively
                if tool_call.function.arguments:
                    await self._stream_function_arguments(
                        request_id, created_time, model, i, tool_call,
                        system_fingerprint, service_tier
                    )
            
            # Signal completion of tool calls
            completion_chunk = ChatCompletionChunk(
                id=request_id,
                created=created_time,
                model=model,
                choices=[{
                    "index": 0,
                    "delta": {},
                    "finish_reason": "tool_calls"
                }],
                system_fingerprint=system_fingerprint,
                service_tier=service_tier
            )
            
            yield f"data: {completion_chunk.model_dump_json()}\n\n"
            
        except Exception as e:
            self.logger.error(f"Function call streaming failed: {e}")
            error_chunk = {
                "error": {
                    "message": f"Streaming error: {str(e)}",
                    "type": "streaming_error"
                }
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"
    
    async def _stream_function_arguments(
        self,
        request_id: str,
        created_time: int,
        model: str,
        tool_index: int,
        tool_call: ToolCall,
        system_fingerprint: Optional[str],
        service_tier: str
    ) -> None:
        """Stream function arguments progressively"""
        
        try:
            arguments = tool_call.function.arguments
            
            # Parse arguments to JSON if it's a string
            if isinstance(arguments, str):
                try:
                    args_dict = json.loads(arguments)
                except json.JSONDecodeError:
                    args_dict = {"raw": arguments}
            else:
                args_dict = arguments
            
            # Stream arguments in chunks
            args_json = json.dumps(args_dict, separators=(',', ':'))
            chunk_size = 20  # Stream in small chunks
            
            for i in range(0, len(args_json), chunk_size):
                chunk = args_json[i:i+chunk_size]
                
                argument_chunk = ChatCompletionChunk(
                    id=request_id,
                    created=created_time,
                    model=model,
                    choices=[{
                        "index": 0,
                        "delta": {
                            "tool_calls": [{
                                "index": tool_index,
                                "function": {
                                    "arguments": chunk
                                }
                            }]
                        },
                        "finish_reason": None
                    }],
                    system_fingerprint=system_fingerprint,
                    service_tier=service_tier
                )
                
                yield f"data: {argument_chunk.model_dump_json()}\n\n"
                await asyncio.sleep(0.01)  # Small delay for streaming effect
        
        except Exception as e:
            self.logger.error(f"Argument streaming failed: {e}")
    
    async def stream_tool_results(
        self,
        tool_results: List[ChatMessage],
        request_id: Optional[str] = None,
        model: str = "pms-agent",
        system_fingerprint: Optional[str] = None,
        service_tier: str = "default"
    ) -> AsyncGenerator[str, None]:
        """
        Stream tool execution results
        
        Args:
            tool_results: List of tool result messages
            request_id: Request ID for consistency
            model: Model name
            system_fingerprint: System fingerprint
            service_tier: Service tier
            
        Yields:
            Server-sent event formatted chunks
        """
        
        try:
            request_id = request_id or f"chatcmpl-{uuid4().hex}"
            created_time = int(time.time())
            
            # Stream each tool result
            for i, result in enumerate(tool_results):
                if result.role == "tool":
                    result_chunk = ChatCompletionChunk(
                        id=request_id,
                        created=created_time,
                        model=model,
                        choices=[{
                            "index": 0,
                            "delta": {
                                "content": f"Tool {i+1} Result: {result.content}"
                            },
                            "finish_reason": None
                        }],
                        system_fingerprint=system_fingerprint,
                        service_tier=service_tier
                    )
                    
                    yield f"data: {result_chunk.model_dump_json()}\n\n"
                    await asyncio.sleep(0.01)
            
        except Exception as e:
            self.logger.error(f"Tool result streaming failed: {e}")
    
    async def stream_content_with_tools(
        self,
        content: str,
        tool_calls: Optional[List[ToolCall]] = None,
        request_id: Optional[str] = None,
        model: str = "pms-agent",
        usage: Optional[ChatCompletionUsage] = None,
        system_fingerprint: Optional[str] = None,
        service_tier: str = "default"
    ) -> AsyncGenerator[str, None]:
        """
        Stream mixed content and tool calls response
        
        Args:
            content: Text content to stream
            tool_calls: Optional tool calls included
            request_id: Request ID for consistency
            model: Model name
            usage: Token usage information
            system_fingerprint: System fingerprint
            service_tier: Service tier
            
        Yields:
            Server-sent event formatted chunks
        """
        
        try:
            request_id = request_id or f"chatcmpl-{uuid4().hex}"
            created_time = int(time.time())
            
            # Start with role chunk
            role_chunk = ChatCompletionChunk(
                id=request_id,
                created=created_time,
                model=model,
                choices=[{
                    "index": 0,
                    "delta": {"role": "assistant"},
                    "finish_reason": None
                }],
                system_fingerprint=system_fingerprint,
                service_tier=service_tier
            )
            
            yield f"data: {role_chunk.model_dump_json()}\n\n"
            
            # Stream tool calls first if they exist
            if tool_calls:
                async for chunk in self.stream_function_calling_response(
                    tool_calls, request_id, model, system_fingerprint, service_tier
                ):
                    yield chunk
            else:
                # Stream content progressively
                await self._stream_content_progressively(
                    content, request_id, created_time, model,
                    system_fingerprint, service_tier
                )
            
            # Final chunk with usage and finish reason
            finish_reason = "tool_calls" if tool_calls else "stop"
            
            final_chunk = ChatCompletionChunk(
                id=request_id,
                created=created_time,
                model=model,
                choices=[{
                    "index": 0,
                    "delta": {},
                    "finish_reason": finish_reason
                }],
                usage=usage,
                system_fingerprint=system_fingerprint,
                service_tier=service_tier
            )
            
            yield f"data: {final_chunk.model_dump_json()}\n\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            self.logger.error(f"Content streaming failed: {e}")
    
    async def _stream_content_progressively(
        self,
        content: str,
        request_id: str,
        created_time: int,
        model: str,
        system_fingerprint: Optional[str],
        service_tier: str
    ) -> None:
        """Stream text content progressively"""
        
        chunk_size = 10  # Stream in small chunks
        
        for i in range(0, len(content), chunk_size):
            chunk = content[i:i+chunk_size]
            
            content_chunk = ChatCompletionChunk(
                id=request_id,
                created=created_time,
                model=model,
                choices=[{
                    "index": 0,
                    "delta": {"content": chunk},
                    "finish_reason": None
                }],
                system_fingerprint=system_fingerprint,
                service_tier=service_tier
            )
            
            yield f"data: {content_chunk.model_dump_json()}\n\n"
            await asyncio.sleep(0.01)
    
    def create_detailed_usage(
        self,
        prompt_tokens: int,
        completion_tokens: int,
        cached_tokens: int = 0,
        audio_tokens: int = 0,
        reasoning_tokens: int = 0,
        accepted_prediction_tokens: int = 0,
        rejected_prediction_tokens: int = 0
    ) -> ChatCompletionUsage:
        """
        Create detailed usage breakdown (using estimation approach)
        """
        
        return ChatCompletionUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            prompt_tokens_details=PromptTokensDetails(
                cached_tokens=cached_tokens,
                audio_tokens=audio_tokens
            ),
            completion_tokens_details=CompletionTokensDetails(
                reasoning_tokens=reasoning_tokens,
                audio_tokens=audio_tokens,
                accepted_prediction_tokens=accepted_prediction_tokens,
                rejected_prediction_tokens=rejected_prediction_tokens
            )
        )
    
    def estimate_tokens_from_text(self, text: str) -> int:
        """
        Rough token estimation (4 chars per token as approximation)
        Maintains current approach while providing structured breakdown
        """
        
        if not text:
            return 0
        return max(1, len(text) // 4)
    
    def estimate_tokens_from_tools(self, tool_calls: List[ToolCall]) -> int:
        """
        Estimate tokens from tool calls
        """
        
        total_chars = 0
        
        for tool_call in tool_calls:
            # Function name
            total_chars += len(tool_call.function.name) * 2  # Rough multiplier
            
            # Arguments
            args = tool_call.function.arguments
            if isinstance(args, str):
                total_chars += len(args)
            elif isinstance(args, dict):
                total_chars += len(json.dumps(args, separators=(',', ':')))
        
        return max(1, total_chars // 4)
    
    def create_system_fingerprint(
        self,
        model: str = "pms-agent",
        environment: str = "development"
    ) -> str:
        """
        Generate deterministic system fingerprint
        Based on model and environment configuration
        """
        
        import hashlib
        
        fingerprint_data = f"{model}:{environment}:{time.time() // 3600}"  # Hourly changes
        hash_object = hashlib.md5(fingerprint_data.encode())
        return f"fp_hotel_ai_{hash_object.hexdigest()[:12]}"
    
    async def prepare_streaming_response(
        self,
        is_function_calling: bool,
        content: str,
        tool_calls: Optional[List[ToolCall]],
        request_id: Optional[str] = None,
        model: str = "pms-agent"
    ) -> AsyncGenerator[str, None]:
        """
        Prepare and stream appropriate response type based on content
        """
        
        try:
            # Create system fingerprint
            system_fingerprint = self.create_system_fingerprint(model)
            
            # Calculate usage
            prompt_tokens = self.estimate_tokens_from_text(content)
            completion_tokens = self.estimate_tokens_from_text(content)
            tool_tokens = self.estimate_tokens_from_tools(tool_calls or [])
            
            total_completion = completion_tokens + tool_tokens
            
            usage = self.create_detailed_usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=total_completion
            )
            
            if is_function_calling and tool_calls:
                # Stream function calls
                async for chunk in self.stream_content_with_tools(
                    content, tool_calls, request_id, model,
                    usage, system_fingerprint
                ):
                    yield chunk
            else:
                # Stream regular content
                async for chunk in self.stream_content_with_tools(
                    content, None, request_id, model,
                    usage, system_fingerprint
                ):
                    yield chunk
            
        except Exception as e:
            self.logger.error(f"Streaming response preparation failed: {e}")
            error_chunk = {
                "error": {
                    "message": f"Streaming preparation error: {str(e)}",
                    "type": "preparation_error"
                }
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"
            yield "data: [DONE]\n\n"
    
    def validate_streaming_request(
        self,
        stream: bool,
        stream_options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Validate streaming request parameters
        """
        
        validation_result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check stream_options consistency
        if stream_options and not stream:
            validation_result["errors"].append(
                "stream_options provided but stream is False"
            )
            validation_result["is_valid"] = False
        
        # Validate stream_options if provided
        if stream_options:
            if not isinstance(stream_options, dict):
                validation_result["errors"].append(
                    "stream_options must be an object"
                )
                validation_result["is_valid"] = False
            else:
                # Check include_usage
                if "include_usage" in stream_options:
                    if not isinstance(stream_options["include_usage"], bool):
                        validation_result["errors"].append(
                            "stream_options.include_usage must be boolean"
                        )
                        validation_result["is_valid"] = False
        
        return validation_result