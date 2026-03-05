# app/shared/__init__.py
"""
Shared utilities module for Hotel AI System
Provides base managers, fallback managers, and common utilities.
"""

from .base_manager import BaseManager, FallbackManager
from .fallback_manager import UnifiedFallbackManager, unified_fallback_manager

__all__ = [
    "BaseManager",
    "FallbackManager", 
    "UnifiedFallbackManager",
    "unified_fallback_manager",
]
