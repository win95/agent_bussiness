# infrastructure/erp_gateway.py
"""
Unified ERP Gateway with Circuit Breaker Pattern
Provides resilient access to ERP systems with proper error handling and retries
"""

import asyncio
import logging
from typing import Dict, Any, Optional, Type, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from contextlib import asynccontextmanager

from core.dependency_injection import BaseService, IService
from infrastructure.erp_adapters.base_adapter import BaseERPAdapter

logger = logging.getLogger(__name__)

class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration"""
    failure_threshold: int = 5
    timeout: int = 60  # seconds
    expected_exception: Type = Exception

class CircuitBreaker:
    """Circuit breaker implementation"""
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.failure_count = 0
        self.failure_timeout = 0
        self.state = CircuitState.CLOSED
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    async def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self.state == CircuitState.OPEN:
            if datetime.utcnow().timestamp() < self.failure_timeout:
                raise Exception(f"Circuit breaker is OPEN: {self.config.failure_threshold} failures reached")
            else:
                self.state = CircuitState.HALF_OPEN
                self.logger.info("Circuit breaker moving to HALF_OPEN")
        
        try:
            result = await func(*args, **kwargs)
            
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.logger.info("Circuit breaker moving to CLOSED")
            
            return result
            
        except self.config.expected_exception as e:
            self.failure_count += 1
            self.logger.warning(f"Operation failed: {e}, failure count: {self.failure_count}")
            
            if self.failure_count >= self.config.failure_threshold:
                self.state = CircuitState.OPEN
                self.failure_timeout = datetime.utcnow().timestamp() + self.config.timeout
                self.logger.error(f"Circuit breaker OPEN: {self.config.failure_threshold} failures reached")
            
            raise

class TransactionManager:
    """Distributed transaction manager for ERP operations"""
    
    def __init__(self):
        self.transactions = {}
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
    
    @asynccontextmanager
    async def transaction(self, transaction_id: Optional[str] = None):
        """Create a new transaction context"""
        if transaction_id is None:
            transaction_id = f"tx_{datetime.utcnow().timestamp()}"
        
        self.transactions[transaction_id] = {
            'operations': [],
            'started_at': datetime.utcnow(),
            'status': 'active'
        }
        
        try:
            yield transaction_id
            self.transactions[transaction_id]['status'] = 'committed'
            self.logger.info(f"Transaction {transaction_id} committed")
        except Exception as e:
            self.transactions[transaction_id]['status'] = 'aborted'
            self.transactions[transaction_id]['error'] = str(e)
            self.logger.error(f"Transaction {transaction_id} aborted: {e}")
            raise
        finally:
            # Clean up old transactions (older than 1 hour)
            cutoff = datetime.utcnow() - timedelta(hours=1)
            self.transactions = {
                tx_id: tx_data for tx_id, tx_data in self.transactions.items()
                if tx_data['started_at'] > cutoff
            }
    
    def add_operation(self, transaction_id: str, operation: Dict[str, Any]):
        """Add operation to transaction"""
        if transaction_id not in self.transactions:
            raise ValueError(f"Transaction {transaction_id} not found")
        
        self.transactions[transaction_id]['operations'].append({
            **operation,
            'timestamp': datetime.utcnow()
        })
    
    def get_transaction_status(self, transaction_id: str) -> Optional[Dict[str, Any]]:
        """Get transaction status"""
        return self.transactions.get(transaction_id)

class IERPGateway(IService):
    """Interface for ERP Gateway"""
    
    @abstractmethod
    async def execute_operation(self, operation: str, params: Dict[str, Any]) -> Any:
        """Execute an ERP operation"""
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Check ERP system health"""
        pass

class ERPGateway(BaseService, IERPGateway):
    """Unified ERP Gateway with resilience patterns"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.adapter = kwargs.get('adapter')
        self.circuit_breaker = CircuitBreaker(
            CircuitBreakerConfig(
                failure_threshold=getattr(self, 'failure_threshold', 5),
                timeout=getattr(self, 'timeout', 60),
                expected_exception=getattr(self, 'expected_exception', Exception)
            )
        )
        self.transaction_manager = TransactionManager()
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        
        if not self.adapter:
            raise ValueError("ERP adapter is required")
    
    async def initialize(self) -> None:
        """Initialize ERP Gateway"""
        self.logger.info(f"Initializing ERP Gateway with {type(self.adapter).__name__}")
        
        # Test connection
        await self.health_check()
        self.logger.info("ERP Gateway initialized successfully")
    
    async def cleanup(self) -> None:
        """Cleanup ERP Gateway"""
        self.logger.info("Cleaning up ERP Gateway")
        
        # Clean up adapter if it has cleanup method
        if hasattr(self.adapter, 'cleanup'):
            await self.adapter.cleanup()
    
    @circuit_breaker.call
    async def execute_operation(self, operation: str, params: Dict[str, Any]) -> Any:
        """Execute an ERP operation with circuit breaker protection"""
        try:
            self.logger.debug(f"Executing ERP operation: {operation}")
            
            # Route to appropriate adapter method
            if hasattr(self.adapter, operation):
                method = getattr(self.adapter, operation)
                
                if asyncio.iscoroutinefunction(method):
                    result = await method(**params)
                else:
                    result = method(**params)
                
                self.logger.debug(f"ERP operation {operation} completed successfully")
                return result
            else:
                raise ValueError(f"Operation {operation} not supported by adapter")
                
        except Exception as e:
            self.logger.error(f"ERP operation {operation} failed: {e}")
            raise
    
    async def execute_transactional_operation(
        self, 
        operations: list[tuple[str, Dict[str, Any]]]
    ) -> list[Any]:
        """Execute multiple operations in a transaction"""
        async with self.transaction_manager.transaction() as tx_id:
            results = []
            
            for operation, params in operations:
                # Add operation to transaction
                self.transaction_manager.add_operation(tx_id, {
                    'operation': operation,
                    'params': params
                })
                
                # Execute operation
                result = await self.execute_operation(operation, params)
                results.append(result)
            
            return results
    
    async def health_check(self) -> Dict[str, Any]:
        """Check ERP system health"""
        try:
            # Try to ping the ERP system
            if hasattr(self.adapter, 'test_connection'):
                is_connected = await self.adapter.test_connection()
            else:
                # Fallback health check
                try:
                    await self.execute_operation('get_status', {})
                    is_connected = True
                except:
                    is_connected = False
            
            # Get circuit breaker status
            circuit_status = {
                'state': self.circuit_breaker.state.value,
                'failure_count': self.circuit_breaker.failure_count,
                'failure_threshold': self.circuit_breaker.config.failure_threshold
            }
            
            return {
                'status': 'healthy' if is_connected else 'unhealthy',
                'connected': is_connected,
                'circuit_breaker': circuit_status,
                'adapter_type': type(self.adapter).__name__,
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    async def get_adapter_info(self) -> Dict[str, Any]:
        """Get information about the ERP adapter"""
        return {
            'adapter_type': type(self.adapter).__name__,
            'supported_operations': [
                method for method in dir(self.adapter)
                if not method.startswith('_') and callable(getattr(self.adapter, method))
            ],
            'configuration': getattr(self.adapter, 'config', {})
        }
    
    async def force_reset_circuit(self):
        """Force reset the circuit breaker (for recovery)"""
        self.circuit_breaker.state = CircuitState.CLOSED
        self.circuit_breaker.failure_count = 0
        self.circuit_breaker.failure_timeout = 0
        self.logger.warning("Circuit breaker manually reset")

class ERPHealthStatus:
    """ERP Health Status data class"""
    
    def __init__(self, response: Dict[str, Any]):
        self.status = response.get('status', 'unknown')
        self.connected = response.get('connected', False)
        self.circuit_breaker = response.get('circuit_breaker', {})
        self.adapter_type = response.get('adapter_type', 'Unknown')
        self.timestamp = response.get('timestamp', datetime.utcnow().isoformat())
        self.error = response.get('error', None)
    
    @property
    def is_healthy(self) -> bool:
        """Check if ERP is healthy"""
        return self.status == 'healthy' and self.connected
    
    @property
    def is_circuit_open(self) -> bool:
        """Check if circuit breaker is open"""
        return self.circuit_breaker.get('state') == CircuitState.OPEN.value

# Factory for creating ERP Gateway
class ERPGatewayFactory:
    """Factory for creating ERP Gateway instances"""
    
    @staticmethod
    def create_gateway(adapter: BaseERPAdapter, **kwargs) -> ERPGateway:
        """Create an ERP Gateway instance"""
        return ERPGateway(
            adapter=adapter,
            **kwargs
        )