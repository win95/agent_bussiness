# app/api/tools/enhanced_router.py
"""
Enhanced Tools API Router with Advanced Features
Extends the basic tools API with search, versioning, and marketplace functionality
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

from fastapi import APIRouter, HTTPException, Query, Depends, Body, BackgroundTasks
from pydantic import BaseModel

from core.admin_auth import verify_admin_auth, require_permission
from api.tools.registry import get_tools_registry
from api.tools.base import UnifiedTool

logger = logging.getLogger(__name__)

# Create enhanced tools router
router = APIRouter(prefix="/tools", tags=["Enhanced Tools Management"])

# Enhanced Models
class ToolSearchParams(BaseModel):
    """Advanced tool search parameters"""
    query: Optional[str] = None
    category: Optional[str] = None
    property_type: Optional[str] = None
    tags: Optional[List[str]] = None
    version: Optional[str] = None
    is_active: Optional[bool] = None
    sort_by: Optional[str] = "name"
    sort_order: Optional[str] = "asc"
    limit: int = 50
    offset: int = 0

class ToolSwapRequest(BaseModel):
    """Tool swap/exchange request"""
    tool_id: str
    target_agent_id: Optional[str] = None
    swap_type: str = "exchange"  # exchange, swap, transfer
    reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}

class ToolVersionInfo(BaseModel):
    """Tool version information"""
    version: str
    release_date: datetime
    changelog: str
    breaking_changes: bool
    deprecated: bool
    migration_guide: Optional[str] = None

class ToolPerformanceMetrics(BaseModel):
    """Tool performance metrics"""
    tool_id: str
    execution_count: int
    average_duration_ms: float
    success_rate: float
    error_count: int
    last_execution: datetime
    performance_score: float

class ToolMarketplaceItem(BaseModel):
    """Tool marketplace item"""
    tool_id: str
    name: str
    description: str
    category: str
    property_types: List[str]
    author: str
    version: str
    rating: float
    downloads: int
    tags: List[str]
    is_premium: bool
    price: Optional[str] = None
    documentation_url: str
    created_at: datetime
    updated_at: datetime

# Enhanced Endpoints

@router.get("/search", response_model=Dict[str, Any])
async def search_tools(
    params: ToolSearchParams = Depends(),
    auth: dict = Depends(verify_admin_auth)
):
    """Advanced tool search with filtering and pagination"""
    try:
        registry = get_tools_registry()
        
        # Get all tools from registry
        all_tools = registry.get_all_tools()
        
        # Apply filters
        filtered_tools = all_tools
        
        if params.query:
            query_lower = params.query.lower()
            filtered_tools = [
                tool for tool in filtered_tools
                if query_lower in tool.name.lower() or 
                   query_lower in tool.description.lower()
            ]
        
        if params.category:
            filtered_tools = [
                tool for tool in filtered_tools
                if tool.category == params.category
            ]
        
        if params.property_type:
            filtered_tools = [
                tool for tool in filtered_tools
                if params.property_type in tool.property_types
            ]
        
        if params.tags:
            filtered_tools = [
                tool for tool in filtered_tools
                if any(tag in tool.tags for tag in params.tags)
            ]
        
        if params.version:
            filtered_tools = [
                tool for tool in filtered_tools
                if hasattr(tool, 'version') and tool.version == params.version
            ]
        
        if params.is_active is not None:
            filtered_tools = [
                tool for tool in filtered_tools
                if tool.is_active == params.is_active
            ]
        
        # Sort results
        reverse_sort = params.sort_order.lower() == "desc"
        sort_key = params.sort_by or "name"
        
        try:
            filtered_tools.sort(
                key=lambda x: getattr(x, sort_key, x.name),
                reverse=reverse_sort
            )
        except AttributeError:
            # Default sorting by name if sort key doesn't exist
            filtered_tools.sort(key=lambda x: x.name, reverse=reverse_sort)
        
        # Paginate
        total_count = len(filtered_tools)
        start_idx = params.offset
        end_idx = start_idx + params.limit
        paginated_tools = filtered_tools[start_idx:end_idx]
        
        return {
            "success": True,
            "tools": [
                {
                    "tool_id": tool.name,
                    "name": tool.name,
                    "description": tool.description,
                    "category": tool.category,
                    "property_types": tool.property_types,
                    "version": getattr(tool, 'version', '1.0.0'),
                    "is_active": getattr(tool, 'is_active', True),
                    "tags": getattr(tool, 'tags', []),
                    "author": getattr(tool, 'author', 'System'),
                    "created_at": getattr(tool, 'created_at', datetime.utcnow()),
                }
                for tool in paginated_tools
            ],
            "pagination": {
                "total_count": total_count,
                "limit": params.limit,
                "offset": params.offset,
                "has_next": end_idx < total_count,
                "has_previous": start_idx > 0,
                "next_offset": end_idx if end_idx < total_count else None,
                "previous_offset": max(0, start_idx - params.limit) if start_idx > 0 else None
            },
            "search_params": params.dict(),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Tool search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{tool_id}/versions", response_model=Dict[str, Any])
async def get_tool_versions(
    tool_id: str,
    auth: dict = Depends(verify_admin_auth)
):
    """Get version history for a specific tool"""
    try:
        registry = get_tools_registry()
        tool = registry.get_tool(tool_id)
        
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found")
        
        # Mock version history (in real implementation, this would come from database)
        versions = [
            ToolVersionInfo(
                version="1.0.0",
                release_date=datetime.utcnow() - timedelta(days=365),
                changelog="Initial release",
                breaking_changes=False,
                deprecated=False
            ),
            ToolVersionInfo(
                version="1.1.0",
                release_date=datetime.utcnow() - timedelta(days=180),
                changelog="Added advanced filtering capabilities",
                breaking_changes=False,
                deprecated=False,
                migration_guide="No migration needed"
            ),
            ToolVersionInfo(
                version="2.0.0",
                release_date=datetime.utcnow() - timedelta(days=30),
                changelog="Complete rewrite with enhanced performance",
                breaking_changes=True,
                deprecated=False,
                migration_guide="Update tool calls to use new parameter format"
            )
        ]
        
        return {
            "success": True,
            "tool_id": tool_id,
            "tool_name": tool.name,
            "current_version": "2.0.0",
            "versions": [version.dict() for version in versions],
            "download_count": 1247,
            "last_updated": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get tool versions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{tool_id}/metrics", response_model=Dict[str, Any])
async def get_tool_metrics(
    tool_id: str,
    days: int = Query(30, ge=1, le=365, description="Metrics period in days"),
    auth: dict = Depends(verify_admin_auth)
):
    """Get performance metrics for a specific tool"""
    try:
        registry = get_tools_registry()
        tool = registry.get_tool(tool_id)
        
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found")
        
        # Mock performance metrics (in real implementation, this would come from monitoring system)
        metrics = ToolPerformanceMetrics(
            tool_id=tool_id,
            execution_count=1547,
            average_duration_ms=125.5,
            success_rate=98.7,
            error_count=20,
            last_execution=datetime.utcnow() - timedelta(minutes=15),
            performance_score=87.3
        )
        
        return {
            "success": True,
            "tool_id": tool_id,
            "tool_name": tool.name,
            "metrics_period_days": days,
            "metrics": metrics.dict(),
            "health_status": "healthy" if metrics.performance_score > 80 else "degraded",
            "performance_trend": "improving",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get tool metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# @router.post("/{tool_id}/swap", response_model=Dict[str, Any])
# async def swap_tool_capabilities(
#     tool_id: str,
#     swap_request: ToolSwapRequest = Body(...),
#     background_tasks: BackgroundTasks = BackgroundTasks(),
#     auth: dict = Depends(require_permission("tools_swap"))
# ):
    """Swap tool capabilities between agents or systems"""
    try:
        registry = get_tools_registry()
        tool = registry.get_tool(tool_id)
        
        if not tool:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found")
        
        # Process swap request
        swap_id = f"swap_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Log swap operation
        logger.info(f"Tool swap initiated: {tool_id} -> {swap_request.target_agent_id}")
        
        # Background processing for swap operation
        background_tasks.add_task(
            process_tool_swap,
            swap_id,
            tool_id,
            swap_request.dict()
        )
        
        return {
            "success": True,
            "swap_id": swap_id,
            "tool_id": tool_id,
            "tool_name": tool.name,
            "swap_type": swap_request.swap_type,
            "target_agent_id": swap_request.target_agent_id,
            "status": "processing",
            "estimated_completion": (datetime.utcnow() + timedelta(minutes=5)).isoformat(),
            "message": "Tool swap operation initiated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tool swap failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/marketplace", response_model=Dict[str, Any])
async def get_tool_marketplace(
    category: Optional[str] = Query(None, description="Filter by category"),
    property_type: Optional[str] = Query(None, description="Filter by property type"),
    tags: Optional[List[str]] = Query(None, description="Filter by tags"),
    is_premium: Optional[bool] = Query(None, description="Filter premium tools"),
    sort_by: str = Query("rating", description="Sort by field"),
    limit: int = Query(20, ge=1, le=100, description="Results limit"),
    offset: int = Query(0, ge=0, description="Results offset"),
    auth: dict = Depends(verify_admin_auth)
):
    """Get available tools from marketplace"""
    try:
        # Mock marketplace data (in real implementation, this would come from external marketplace)
        marketplace_tools = [
            ToolMarketplaceItem(
                tool_id="advanced_analytics",
                name="Advanced Analytics Tool",
                description="Comprehensive analytics and reporting for hotel operations",
                category="analytics",
                property_types=["hotel", "apartment"],
                author="Hotel AI Systems",
                version="3.2.1",
                rating=4.7,
                downloads=5423,
                tags=["analytics", "reporting", "dashboard"],
                is_premium=True,
                price="$49.99/month",
                documentation_url="https://docs.hotel-ai.com/tools/advanced_analytics",
                created_at=datetime.utcnow() - timedelta(days=180),
                updated_at=datetime.utcnow() - timedelta(days=15)
            ),
            ToolMarketplaceItem(
                tool_id="guest_communication",
                name="Guest Communication Hub",
                description="Multi-channel communication platform for guest services",
                category="communication",
                property_types=["hotel", "apartment"],
                author="Third Party Developer",
                version="2.1.0",
                rating=4.2,
                downloads=3214,
                tags=["messaging", "notifications", "multi-language"],
                is_premium=False,
                price=None,
                documentation_url="https://docs.hotel-ai.com/tools/guest_communication",
                created_at=datetime.utcnow() - timedelta(days=90),
                updated_at=datetime.utcnow() - timedelta(days=5)
            )
        ]
        
        # Apply filters
        filtered_tools = marketplace_tools
        
        if category:
            filtered_tools = [tool for tool in filtered_tools if tool.category == category]
        
        if property_type:
            filtered_tools = [tool for tool in filtered_tools if property_type in tool.property_types]
        
        if tags:
            filtered_tools = [
                tool for tool in filtered_tools
                if any(tag in tool.tags for tag in tags)
            ]
        
        if is_premium is not None:
            filtered_tools = [tool for tool in filtered_tools if tool.is_premium == is_premium]
        
        # Sort results
        reverse_sort = sort_by.lower() in ["rating", "downloads", "updated_at"]
        sort_key = sort_by or "rating"
        
        try:
            filtered_tools.sort(
                key=lambda x: getattr(x, sort_key, x.rating),
                reverse=reverse_sort
            )
        except AttributeError:
            filtered_tools.sort(key=lambda x: x.rating, reverse=reverse_sort)
        
        # Paginate
        total_count = len(filtered_tools)
        start_idx = offset
        end_idx = start_idx + limit
        paginated_tools = filtered_tools[start_idx:end_idx]
        
        return {
            "success": True,
            "tools": [tool.dict() for tool in paginated_tools],
            "pagination": {
                "total_count": total_count,
                "limit": limit,
                "offset": offset,
                "has_next": end_idx < total_count,
                "has_previous": start_idx > 0
            },
            "filters": {
                "category": category,
                "property_type": property_type,
                "tags": tags,
                "is_premium": is_premium
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get marketplace tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# @router.post("/marketplace/{tool_id}/install", response_model=Dict[str, Any])
# async def install_marketplace_tool(
#     tool_id: str,
#     target_agent_id: Optional[str] = Body(None, description="Target agent for tool installation"),
#     background_tasks: BackgroundTasks = BackgroundTasks(),
#     auth: dict = Depends(require_permission("tools_install"))
# ):
    """Install tool from marketplace"""
    try:
        # Mock marketplace tool lookup
        marketplace_tools = {
            "advanced_analytics": {
                "name": "Advanced Analytics Tool",
                "version": "3.2.1",
                "download_url": "https://marketplace.hotel-ai.com/download/advanced_analytics",
                "dependencies": ["numpy", "pandas", "matplotlib"]
            },
            "guest_communication": {
                "name": "Guest Communication Hub",
                "version": "2.1.0",
                "download_url": "https://marketplace.hotel-ai.com/download/guest_communication",
                "dependencies": ["websockets", "redis"]
            }
        }
        
        tool_info = marketplace_tools.get(tool_id)
        if not tool_info:
            raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found in marketplace")
        
        installation_id = f"install_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Background installation process
        background_tasks.add_task(
            install_marketplace_tool_task,
            installation_id,
            tool_id,
            tool_info,
            target_agent_id
        )
        
        logger.info(f"Tool installation initiated: {tool_id}")
        
        return {
            "success": True,
            "installation_id": installation_id,
            "tool_id": tool_id,
            "tool_name": tool_info["name"],
            "target_agent_id": target_agent_id,
            "status": "downloading",
            "estimated_completion": (datetime.utcnow() + timedelta(minutes=10)).isoformat(),
            "message": "Tool installation initiated successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Tool installation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Background task functions
async def process_tool_swap(swap_id: str, tool_id: str, swap_request: Dict[str, Any]):
    """Background task to process tool swap"""
    try:
        # Simulate swap processing
        await asyncio.sleep(2)  # Simulate processing time
        
        logger.info(f"Tool swap completed: {swap_id}")
        
        # In real implementation, this would:
        # 1. Validate swap request
        # 2. Check agent permissions
        # 3. Update agent configurations
        # 4. Notify relevant systems
        # 5. Log completion
        
    except Exception as e:
        logger.error(f"Tool swap background task failed: {e}")

async def install_marketplace_tool_task(
    installation_id: str,
    tool_id: str,
    tool_info: Dict[str, Any],
    target_agent_id: Optional[str]
):
    """Background task to install marketplace tool"""
    try:
        # Simulate installation steps
        steps = [
            "Downloading tool package...",
            "Validating dependencies...",
            "Installing components...",
            "Configuring settings...",
            "Running post-install tests..."
        ]
        
        for i, step in enumerate(steps):
            await asyncio.sleep(1)  # Simulate processing time
            logger.info(f"Installation {installation_id}: Step {i+1}/{len(steps)} - {step}")
        
        logger.info(f"Tool installation completed: {installation_id}")
        
        # In real implementation, this would:
        # 1. Download tool package
        # 2. Verify package integrity
        # 3. Install dependencies
        # 4. Configure tool settings
        # 5. Update tool registry
        # 6. Run validation tests
        
    except Exception as e:
        logger.error(f"Tool installation background task failed: {e}")

# Import asyncio for background tasks
import asyncio