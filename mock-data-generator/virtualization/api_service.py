"""
Virtualization API Service
REST API service for hotel virtualization system
Provides endpoints for agents, guests, coordination, and system metrics
"""

import asyncio
import logging
import uuid
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Response, status, Query, Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, validator
from contextlib import asynccontextmanager

# Import our contracts
from contracts.virtualization_contract import (
    VirtualizationContract, VirtualOperation, AgentStatus, DepartmentFilter, 
    GuestProfileType, VirtualAgent, VirtualGuest, GetAgentsRequest, GetGuestsRequest, CreateAgentRequest,
    CreateGuestRequest, CoordinateAgentRequest, GetMetricsRequest, SystemMetrics
)

logger = logging.getLogger(__name__)

class VirtualizationAPIService:
    """REST API service for virtualization system"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.service_name = "virtualization_service"
        self.base_url = self.config.get("base_url", "http://localhost:8001")
        self.start_time = datetime.utcnow()
        
        # Service metrics
        self.metrics = {
            "requests_processed": 0,
            "total_response_time": 0.0,
            "error_count": 0,
            "avg_response_time_ms": 0.0,
            "concurrent_requests": 0,
            "uptime_hours": 0.0,
            "last_request_time": None
        }
        
        # Request tracking
        self.active_tasks = {}
        
        logger.info(f"Virtualization API Service initialized: {self.service_name}")
    
    async def initialize(self):
        """Initialize the virtualization service"""
        try:
            logger.info(f"Starting {self.service_name}")
            logger.info(f"API endpoint: {self.base_url}")
            
            # Start background task for metrics collection
            asyncio.create_task(self._metrics_loop())
            
            # Simulate service startup time
            self.start_time = datetime.utcnow()
            logger.info(f"{self.service_name} startup complete")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize {self.service_name}: {e}")
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for virtualization service"""
        try:
            uptime_hours = (datetime.utcnow() - self.start_time).total_seconds()
            
            # Check virtualization system status
            is_healthy = uptime_hours > 0 and self.metrics["error_count"] < 10
            
            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "service": self.service_name,
                "uptime_hours": uptime_hours,
                "requests_processed": self.metrics["requests_processed"],
                "error_rate": (
                    (self.metrics["error_count"] / max(self.metrics["metrics["requests_processed"], 1) * 100
                ) if self.metrics["metrics"]["requests_processed"] > 0 else 0.0
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "error",
                "service": self.service_name,
                "error": str(e),
                "uptime_hours": 0.0
            }
    
    async def get_agents(self, 
                      department_filter: Optional[str] = None,
                      status_filter: Optional[str] = None,
                      limit: int = 100,
                      offset: int = 0,
                      include_performance_metrics: bool = False) -> List[VirtualAgent]:
        """Get virtual agents with filtering"""
        request_id = str(uuid.uuid4())
        await self.record_request_start(request_id)
        
        try:
            # Use contract validation
            from contracts.virtualization_contract import GetAgentsRequest
            
            request_data = {
                "department_filter": department_filter,
                "status_filter": status_filter,
                "limit": limit,
                "offset": offset,
                "include_performance_metrics": include_performance_metrics
            }
            
            # Validate request
            is_valid = await self.contract.validate_request(
                VirtualOperation.GET_AGENTS, request_data
            )
            
            if not is_valid:
                logger.warning(f"Invalid get_agents request: {request_data}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid request parameters"
                )
            
            # Record request end
            start_time = time.time()
            
            # Call virtualization layer (simulated for now)
            agents = await self._simulate_get_agents(
                department_filter, status_filter, limit, offset
            )
            
            # Format response according to contract
            response_data = {
                "agents": agents,
                "total_count": len(agents) if agents else 0,
                "has_more": False  # Placeholder - would check if paged
            }
            
            response = await self.format_response("agents_list", response_data, {
                "request_id": request_id,
                "performance_metrics": {
                    "processing_time_ms": (time.time() - start_time) * 1000
                }
            })
            
            # Update metrics
            await self.record_request_end(request_id, True, (time.time() - start_time) * 1000)
            
            return response
            
        except Exception as e:
            logger.error(f"Get agents failed: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Internal server error: {str(e)}"
            )
    
    async def create_agent(self, agent_data: Dict[str, Any]) -> VirtualAgent:
        """Create a new virtual agent"""
        request_id = str(uuid.uuid4())
        await self.record_request_start(request_id)
        
        try:
            # Validate request
            from contracts.virtualization_contract import CreateAgentRequest
            
            request_data = {
                "agent_id": agent_data.get("agent_id"),
                "department": agent_data.get("department"),
                "initial_status": agent_data.get("initial_status"),
                "capabilities": agent_data.get("capabilities", []),
                "performance_config": agent_data.get("performance_config", {})
            }
            
            # Validate request
            is_valid = await self.contract.validate_request(
                VirtualOperation.CREATE_AGENT, request_data
            )
            
            if not is_valid:
                logger.warning(f"Invalid create_agent request: {request_data}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid agent data"
                )
            
            start_time = time.time()
            
            # Create virtual agent
            agent = self._simulate_create_agent(agent_data)
            
            response = await self.format_response("agent_detail", {
                "agent": agent,
                "request_id": request_id,
                "performance_metrics": {
                    "processing_time_ms": (time.time() - start_time) * 1000
                }
            })
            
            # Update metrics
            await self.record_request_end(request_id, True, (time.time() - start_time) * 1000)
            
            return agent
            
        except Exception as e:
            logger.error(f"Create agent failed: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Internal server error: {str(e)}"
            )
    
    async def coordinate_agent(self, agent_id: str, 
                        task_type: str = "manual", 
                        priority: str = "normal", 
                        parameters: Dict[str, Any] = None,
                        target_agent_id: Optional[str] = None,
                        timeout_seconds: int = 300) -> Dict[str, Any]:
        """Coordinate an agent for a task"""
        request_id = str(uuid.uuid4())
        await self.record_request_start(request_id)
        
        try:
            # Validate request
            from contracts.virtualization_contract import CoordinateAgentRequest
            
            request_data = {
                "agent_id": agent_id,
                "task_type": task_type,
                "priority": priority,
                "parameters": parameters,
                "target_agent_id": target_agent_id,
                "timeout_seconds": timeout_seconds
            }
            
            # Validate request
            is_valid = await self.contract.validate_request(
                VirtualOperation.COORDINATE_AGENT, request_data
            )
            
            if not is_valid:
                logger.warning(f"Invalid coordinate_agent request: {request_data}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid coordination request parameters"
                )
            
            start_time = time.time()
            
            # Add to coordination queue (background task)
            task_id = f"coord_{int(time.time())}"
            
            # Simulate coordination (placeholder for now)
            success = await self._simulate_agent_coordination(
                agent_id, task_type, priority, parameters
            )
            
            if not success:
                logger.warning(f"Agent coordination failed: {agent_id}")
            
            response = await self.format_response("coordination_task", {
                "task_id": task_id,
                "status": "queued",
                "agent_id": agent_id,
                "task_type": task_type,
                "priority": priority
                "created_at": datetime.utcnow().isoformat()
            })
            
            # Update metrics
            await self.record_request_end(request_id, success, (time.time() - start_time) * 1000)
            
            return response
            
        except Exception as e:
            logger.error(f"Coordinate agent failed: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Internal server error: {str(e)}"
            )
    
    async def get_guests(self, 
                   profile_filter: Optional[str] = None,
                   loyalty_tier_filter: Optional[str] = None,
                   status_filter: Optional[str] = None,
                   limit: int = 100,
                   offset: int = 0,
                   include_preferences: bool = False,
                   include_booking_history: bool = False) -> List[VirtualGuest]:
        """Get virtual guests with filtering"""
        request_id = str(uuid.uuid4())
        await self.record_request_start(request_id)
        
        try:
            # Validate request
            from contracts.virtualization_contract import GetGuestsRequest
            
            request_data = {
                "profile_filter": profile_filter,
                "loyalty_tier_filter": loyalty_tier_filter,
                "status_filter": status_filter,
                "limit": limit,
                "offset": offset,
                "include_preferences": include_preferences,
                "include_booking_history": include_booking_history
            }
            
            # Validate request
            is_valid = await self.contract.validate_request(
                VirtualOperation.GET_GUESTS, request_data
            )
            
            if not is_valid:
                logger.warning(f"Invalid get_guests request: {request_data}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid guests request parameters"
                )
            
            start_time = time.time()
            
            # Get virtual guests (simulated for now)
            guests = await self._simulate_get_guests(
                profile_filter, loyalty_tier_filter, status_filter, limit, offset,
                include_preferences, include_booking_history
            )
            
            # Format response
            response_data = {
                "guests": guests,
                "total_count": len(guests) if guests else 0,
                "has_more": False,  # Placeholder
            }
            
            response = await self.format_response("guests_list", response_data, {
                "performance_metrics": {
                    "processing_time_ms": (time.time() - start_time) * 1000
                }
            })
            
            # Update metrics
            await self.record_request_end(request_id, True, (time.time() - start_time) * 1000)
            
            return response
            
        except Exception as e:
            logger.error(f"Get guests failed: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Internal server error: {str(e)}"
            )
    
    async def get_metrics(self, metrics_type: str = MetricsType.AGENT_PERFORMANCE, 
                     time_range_hours: int = 24) -> SystemMetrics:
        """Get system metrics"""
        request_id = str(uuid.uuid4())
        await self.record_request_start(request_id)
        
        try:
            # Validate request
            from contracts.virtualization_contract import GetMetricsRequest
            
            request_data = {
                "metrics_type": metrics_type,
                "time_range_hours": time_range_hours,
                "include_agents": True,
                "include_guests": True,
                "include_system": True
                "granularity": "minute"
            }
            
            # Validate request
            is_valid = await self.contract.validate_request(
                VirtualOperation.GET_METRICS, request_data
            )
            
            if not is_valid:
                logger.warning(f"Invalid get_metrics request: {request_data}")
                raise HTTPException(
                    status_code=400,
                    detail="Invalid metrics request parameters"
                )
            
            start_time = time.time()
            
            # Get metrics (simulated for now)
            metrics = await self._simulate_get_metrics(metrics_type, time_range_hours, 
                                               include_agents, include_guests, include_system, granularity)
            
            response = await self.format_response("system_metrics", {
                "metrics": metrics,
                "request_id": request_id,
                "performance_metrics": {
                    "processing_time_ms": (time.time() - start_time) * 1000
                }
            })
            
            # Update metrics
            await self.record_request_end(request_id, True, (time.time() - start_time) * 1000)
            
            return response
            
        except Exception as e:
            logger.error(f"Get metrics failed: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Internal server error: {str(e)}"
            )
    
    async def format_response(self, response_type: str, data: Any, 
                       metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Format response according to contract specification"""
        response = {
            "status": ResponseStatus.SUCCESS,
            "data": data,
            "request_id": metadata.get("request_id") if metadata else None,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        
        return response.dict(exclude_unset=True)
    
    async def record_request_start(self, request_id: str):
        """Record the start of a request for metrics tracking"""
        await self.record_request_start(request_id)
        
    async def record_request_end(self, request_id: str, success: bool, 
                          response_time: float):
        """Record the end of a request"""
        
        # Update metrics
        self.metrics["requests_processed"] += 1
        
        if success:
            self.metrics["total_response_time"] += response_time
        else:
            self.metrics["error_count"] += 1
        
        # Update timing
        self.metrics["avg_response_time"] = (
            self.metrics["total_response_time"] / 
            self.metrics["requests_processed"]
        )
        
        # Update last request time
        self.metrics["last_request_time"] = datetime.utcnow()
        
        return True
    
    # Simulation methods (placeholder implementations)
    async def _simulate_get_agents(self, department_filter: Optional[str], 
                           status_filter: Optional[str], limit: int, offset: int,
                           include_performance_metrics: bool = False):
        """Simulate getting agents"""
        
        # Placeholder implementation
        return [
            VirtualAgent(
                agent_id=f"agent_{i:03d}",
                department="housekeeping",
                status=AgentStatus.IDLE,
                created_at=datetime.utcnow(),
                last_updated=datetime.utcnow(),
                performance={}
            )
            for i in range(min(limit, 20))
        ]
    
    async def _simulate_get_guests(self, profile_filter: Optional[str], 
                          loyalty_tier_filter: Optional[str], status_filter: Optional[str], 
                          limit: int, offset: int,
                          include_preferences: bool = False,
                          include_booking_history: bool = False) -> List[VirtualGuest]:
        """Simulate getting guests"""
        
        return [
            VirtualGuest(
                guest_id=f"guest_{i:03d}",
                name=f"Guest Name {i}",
                email=f"guest{i}@pms-agent.com",
                profile_type=GuestProfileType.LEISURE,
                loyalty_tier="standard",
                preferences={f"preference_{i}": "room_type"},
                total_revenue=float(i * 150.0),
                created_at=datetime.utcnow(),
                last_updated=datetime.utcnow()
            )
            for i in range(min(limit, 20))
        ]
    
    async def _simulate_agent_coordination(self, agent_id: str, task_type: str, 
                             priority: str, parameters: Dict[str, Any],
                             target_agent_id: Optional[str], 
                             timeout_seconds: int) -> bool:
        """Simulate agent coordination"""
        
        # Placeholder implementation
        return {
            "task_id": f"coord_{int(time.time())}",
            "agent_id": agent_id,
            "task_type": task_type,
            "priority": priority,
            "status": "accepted",
            "parameters": parameters,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
    
    async def _simulate_create_agent(self, agent_data: Dict[str, Any]) -> VirtualAgent:
        """Simulate creating an agent"""
        
        return VirtualAgent(
            agent_id=agent_data["agent_id"],
            department=agent_data["department"],
            status=agent_data.get("initial_status", AgentStatus.IDLE),
            created_at=datetime.utcnow(),
            last_updated=datetime.utcnow(),
            capabilities=agent_data.get("capabilities", []),
            performance_config=agent_data.get("performance_config", {})
        )
    
    async def _simulate_get_metrics(self, metrics_type: MetricsType, 
                             time_range_hours: int,
                             include_agents: bool, include_guests: bool,
                             include_system: bool, 
                             granularity: str = "minute") -> SystemMetrics:
        """Simulate getting metrics"""
        
        return SystemMetrics(
            timestamp=datetime.utcnow(),
            total_agents=50,
            total_guests=100,
            active_agents=40,
            system_load=0.75,
            coordination_efficiency=0.85,
            error_rate=0.02,
            throughput=15.2,
            resource_utilization={"cpu": 0.65, "memory": 0.45}
        )