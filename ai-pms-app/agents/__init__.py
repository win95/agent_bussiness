# ai-pms-app/agents/__init__.py
"""
Agents package - Neo4j-based management for Hotel AI.
"""

# Agent managers are available but not auto-instantiated
# Import on demand to avoid circular dependencies

def get_agent_manager():
    """Get the unified agent manager instance"""
    from .unified_agent_manager import UnifiedAgentManager
    return UnifiedAgentManager()

def get_unified_agent_manager():
    """Get the unified agent manager class"""
    from .unified_agent_manager import UnifiedAgentManager
    return UnifiedAgentManager()

# Maintain backward compatibility
def agent_manager():
    """Backward compatibility function"""
    return get_agent_manager()

__all__ = ["get_agent_manager", "get_unified_agent_manager", "agent_manager"]
