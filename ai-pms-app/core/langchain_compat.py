"""
LangChain compatibility utility.
Provides fallback implementations and version compatibility handling for langchain_core components.
"""

import warnings
from typing import Any, Dict, List, Optional, Union
import logging

logger = logging.getLogger(__name__)

# Try to import langchain_core components
LANGCHAIN_AVAILABLE = True
try:
    import langchain_core
    LANGCHAIN_CORE_VERSION = getattr(langchain_core, '__version__', 'unknown')
    
    # Message types
    from langchain_core.messages import (
        AnyMessage, BaseMessage, SystemMessage, HumanMessage, AIMessage, 
        FunctionMessage, ToolMessage, ChatMessage
    )
    
    # Prompts
    from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
    
    # Runnables
    from langchain_core.runnables import (
        Runnable, RunnableParallel, RunnableConfig, RunnablePassthrough
    )
    
    # Tools
    from langchain_core.tools import BaseTool, tool
    
    # Language models
    from langchain_core.language_models import BaseLLM, BaseChatModel
    
    # Callbacks
    from langchain_core.callbacks import BaseCallbackHandler
    
    # Output parsers
    from langchain_core.output_parsers import BaseOutputParser, StrOutputParser
    
    logger.info(f"langchain_core version {LANGCHAIN_CORE_VERSION} loaded successfully")
    
except ImportError as e:
    LANGCHAIN_AVAILABLE = False
    LANGCHAIN_CORE_VERSION = None
    logger.warning(f"langchain_core not available: {e}. Using fallback implementations.")
    
    # Fallback base classes
    class AnyMessage:
        def __init__(self, content: str, additional_kwargs: Optional[Dict] = None):
            self.content = content
            self.additional_kwargs = additional_kwargs or {}
            self.type = self.__class__.__name__.lower().replace("message", "")
    
    class BaseMessage(AnyMessage):
        def __init__(self, content: str, **kwargs):
            super().__init__(content, kwargs)
    
    class SystemMessage(BaseMessage):
        pass
    
    class HumanMessage(BaseMessage):
        pass
    
    class AIMessage(BaseMessage):
        pass
    
    class FunctionMessage(BaseMessage):
        def __init__(self, content: str, name: str):
            super().__init__(content)
            self.name = name
    
    class ToolMessage(BaseMessage):
        def __init__(self, content: str, tool_call_id: str):
            super().__init__(content)
            self.tool_call_id = tool_call_id
    
    class ChatMessage(BaseMessage):
        def __init__(self, content: str, role: str):
            super().__init__(content)
            self.role = role
    
    # Fallback prompt classes
    class ChatPromptTemplate:
        def __init__(self, messages: List[Dict[str, str]]):
            self.messages = messages
        
        def format_messages(self, **kwargs) -> List[BaseMessage]:
            formatted = []
            for msg in self.messages:
                if msg["type"] == "system":
                    formatted.append(SystemMessage(content=msg["prompt"].format(**kwargs)))
                elif msg["type"] == "human":
                    formatted.append(HumanMessage(content=msg["prompt"].format(**kwargs)))
                elif msg["type"] == "ai":
                    formatted.append(AIMessage(content=msg["prompt"].format(**kwargs)))
            return formatted
        
        def invoke(self, input_data: Dict[str, Any]) -> str:
            return "Fallback response: langchain_core not available"
    
    class PromptTemplate:
        def __init__(self, template: str, input_variables: List[str]):
            self.template = template
            self.input_variables = input_variables
        
        def format(self, **kwargs) -> str:
            return self.template.format(**kwargs)
        
        def invoke(self, input_data: Dict[str, Any]) -> str:
            return self.template.format(**input_data)
    
    # Fallback runnable classes (define RunnableConfig first)
    class RunnableConfig:
        def __init__(self, **kwargs):
            self.configurable = kwargs.get('configurable', {})
            self.callbacks = kwargs.get('callbacks', [])
            self.tags = kwargs.get('tags', [])
            self.metadata = kwargs.get('metadata', {})
    
    class Runnable:
        def invoke(self, input_data: Any, config: Optional['RunnableConfig'] = None) -> Any:
            return input_data
        
        def stream(self, input_data: Any, config: Optional['RunnableConfig'] = None):
            yield input_data
    
    class RunnableParallel:
        def __init__(self, steps: Dict[str, Runnable]):
            self.steps = steps
        
        def invoke(self, input_data: Any, config: Optional['RunnableConfig'] = None) -> Dict[str, Any]:
            return {key: runnable.invoke(input_data, config) for key, runnable in self.steps.items()}
    
    class RunnablePassthrough(Runnable):
        def invoke(self, input_data: Any, config: Optional['RunnableConfig'] = None) -> Any:
            return input_data
    
    # Fallback tool classes
    class BaseTool:
        def __init__(self, name: str, description: str):
            self.name = name
            self.description = description
        
        def run(self, *args, **kwargs):
            return f"Tool {self.name} not available: langchain_core missing"
    
    def tool(name: str = None, description: str = None):
        """Fallback tool decorator"""
        def decorator(func):
            # Create a wrapper that looks like a tool
            class FallbackTool:
                def __init__(self, func, name, description):
                    self.func = func
                    self.name = name or func.__name__
                    self.description = description or func.__doc__ or ""
                
                def invoke(self, input_data, config=None):
                    return self.func(input_data)
                
                def run(self, *args, **kwargs):
                    return self.func(*args, **kwargs)
                
                def __call__(self, *args, **kwargs):
                    return self.func(*args, **kwargs)
            
            return FallbackTool(func, name, description)
        return decorator
    
    # Fallback language model classes
    class BaseLLM:
        def __init__(self, **kwargs):
            self.model_name = kwargs.get('model_name', 'fallback')
        
        def invoke(self, prompt: str) -> str:
            return f"LLM not available: langchain_core missing. Received: {prompt[:50]}..."
    
    class BaseChatModel(BaseLLM):
        pass
    
    # Fallback callback handler
    class BaseCallbackHandler:
        def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs):
            pass
        
        def on_llm_end(self, response, **kwargs):
            pass
        
        def on_llm_error(self, error: Exception, **kwargs):
            pass
        
        def on_chain_start(self, serialized: Dict[str, Any], inputs: Dict[str, Any], **kwargs):
            pass
        
        def on_chain_end(self, outputs: Dict[str, Any], **kwargs):
            pass
        
        def on_chain_error(self, error: Exception, **kwargs):
            pass
        
        def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs):
            pass
        
        def on_tool_end(self, output: str, **kwargs):
            pass
        
        def on_tool_error(self, error: Exception, **kwargs):
            pass
    
    # Fallback output parsers
    class BaseOutputParser:
        def parse(self, text: str) -> Any:
            return text
        
        def invoke(self, input_data: str) -> Any:
            return self.parse(input_data)
    
    class StrOutputParser(BaseOutputParser):
        pass

# Version compatibility utilities
def check_langchain_version(min_version: str = "0.2.0") -> bool:
    """Check if langchain_core version meets minimum requirements"""
    if not LANGCHAIN_AVAILABLE:
        return False
    
    if not LANGCHAIN_CORE_VERSION:
        return False
    
    try:
        from packaging import version
        return version.parse(LANGCHAIN_CORE_VERSION) >= version.parse(min_version)
    except ImportError:
        # If packaging not available, do simple string comparison
        return LANGCHAIN_CORE_VERSION >= min_version

def get_langchain_info() -> Dict[str, Any]:
    """Get information about langchain_core availability and version"""
    return {
        "available": LANGCHAIN_AVAILABLE,
        "version": LANGCHAIN_CORE_VERSION,
        "version_ok": check_langchain_version()
    }

# Compatibility warnings
def warn_if_unavailable(feature: str):
    """Issue a warning if langchain_core is not available"""
    if not LANGCHAIN_AVAILABLE:
        warnings.warn(f"langchain_core is not available. {feature} will use fallback implementations.", 
                     UserWarning, stacklevel=3)

# Export compatibility constants
__all__ = [
    'LANGCHAIN_AVAILABLE',
    'LANGCHAIN_CORE_VERSION',
    'check_langchain_version',
    'get_langchain_info',
    'warn_if_unavailable',
    # Message types
    'AnyMessage', 'BaseMessage', 'SystemMessage', 'HumanMessage', 'AIMessage',
    'FunctionMessage', 'ToolMessage', 'ChatMessage',
    # Prompts
    'ChatPromptTemplate', 'PromptTemplate',
    # Runnables
    'Runnable', 'RunnableParallel', 'RunnableConfig', 'RunnablePassthrough',
    # Tools
    'BaseTool', 'tool',
    # Language models
    'BaseLLM', 'BaseChatModel',
    # Callbacks
    'BaseCallbackHandler',
    # Output parsers
    'BaseOutputParser', 'StrOutputParser'
]