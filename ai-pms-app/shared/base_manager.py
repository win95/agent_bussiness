# shared/base_manager.py
"""
Base abstractions for all service managers in Hotel AI PMS.
Provides consistent interface, initialization patterns, and error handling.
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime


class BaseManager(ABC):
    """
    Abstract base class for all service managers.
    Provides consistent initialization, health checking, and error handling patterns.
    """
    
    def __init__(self):
        self._initialized = False
        self._available = False
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    async def initialize(self) -> bool:
        """
        Initialize the manager and its underlying services.
        
        Returns:
            True if initialization successful, False otherwise
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        Check the health and availability of the manager.
        
        Returns:
            Dictionary with health status information
        """
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """
        Gracefully shutdown the manager and clean up resources.
        """
        pass
    
    def _ensure_initialized(self):
        """Ensure the manager is properly initialized before operations"""
        if not self._initialized:
            raise RuntimeError(f"{self.__class__.__name__} not initialized. Call initialize() first.")
    
    @property
    def initialized(self) -> bool:
        """Check if manager is initialized"""
        return self._initialized
    
    @property
    def available(self) -> bool:
        """Check if manager is available for operations"""
        return self._available and self._initialized


class FallbackManager(BaseManager):
    """
    Mixin class for managers that need fallback capabilities.
    Provides automatic fallback operation when primary services are unavailable.
    """
    
    def __init__(self):
        super().__init__()
        self._fallback_enabled = True
        self._fallback_reason = None
    
    async def fallback_operation(self, operation_name: str, primary_result=None, fallback_func=None, *args, **kwargs):
        """
        Execute operation with automatic fallback.
        
        Args:
            operation_name: Name of the operation being performed
            primary_result: Result from primary operation (if any)
            fallback_func: Fallback function to call if primary fails
            *args, **kwargs: Arguments to pass to operation
        
        Returns:
            Result from primary or fallback operation
        """
        if self._available and primary_result is not None:
            return primary_result
        
        if not self._fallback_enabled or fallback_func is None:
            raise RuntimeError(f"{operation_name} failed and no fallback available")
        
        self.logger.warning(f"Using fallback for {operation_name}: {self._fallback_reason or 'Primary service unavailable'}")
        try:
            return await fallback_func(*args, **kwargs)
        except Exception as e:
            self.logger.error(f"Fallback operation {operation_name} also failed: {e}")
            raise
    
    def enable_fallback(self, enabled: bool, reason: Optional[str] = None):
        """Enable or disable fallback capabilities"""
        self._fallback_enabled = enabled
        self._fallback_reason = reason
    
    def set_fallback_reason(self, reason: str):
        """Set the reason for fallback activation"""
        self._fallback_reason = reason