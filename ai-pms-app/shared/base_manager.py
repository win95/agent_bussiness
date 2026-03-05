"""
Base abstractions for all service managers in Hotel AI PMS.
Provides consistent interface, initialization patterns, and error handling.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, Callable, Coroutine, TypeVar

T = TypeVar("T")


class BaseManager(ABC):
    """
    Abstract base class for all service managers.
    Provides consistent initialization, health checking, and error handling patterns.
    """

    _initialized: bool
    _available: bool
    logger: logging.Logger

    def __init__(self) -> None:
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

    @abstractmethod
    async def health_check(self) -> dict[str, Any]:
        """
        Check the health and availability of the manager.

        Returns:
            Dictionary with health status information
        """

    @abstractmethod
    async def shutdown(self) -> None:
        """
        Gracefully shutdown the manager and clean up resources.
        """

    def _ensure_initialized(self) -> None:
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

    _fallback_enabled: bool
    _fallback_reason: str | None

    def __init__(self) -> None:
        super().__init__()
        self._fallback_enabled = True
        self._fallback_reason = None

    async def fallback_operation(
        self,
        operation_name: str,
        primary_result: T | None = None,
        fallback_func: Callable[..., Coroutine[Any, Any, T]] | None = None,
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """
        Execute operation with automatic fallback.

        Args:
            operation_name: Name of the operation being performed
            primary_result: Result from primary operation (if any)
            fallback_func: Fallback function to call if primary fails
            *args: Positional arguments to pass to operation
            **kwargs: Keyword arguments to pass to operation

        Returns:
            Result from primary or fallback operation

        Raises:
            RuntimeError: If operation fails and no fallback is available
        """
        if self._available and primary_result is not None:
            return primary_result

        if not self._fallback_enabled or fallback_func is None:
            raise RuntimeError(f"{operation_name} failed and no fallback available")

        self.logger.warning(
            f"Using fallback for {operation_name}: {self._fallback_reason or 'Primary service unavailable'}"
        )
        try:
            return await fallback_func(*args, **kwargs)
        except Exception as e:
            self.logger.error(f"Fallback operation {operation_name} also failed: {e}")
            raise

    def enable_fallback(self, enabled: bool, reason: str | None = None) -> None:
        """Enable or disable fallback capabilities"""
        self._fallback_enabled = enabled
        self._fallback_reason = reason

    def set_fallback_reason(self, reason: str) -> None:
        """Set the reason for fallback activation"""
        self._fallback_reason = reason
