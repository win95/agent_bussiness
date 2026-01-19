# hotel-ai-app/app/api/routes/graphiti_admin.py
"""
Administrative API endpoints for Graphiti knowledge graph management.
Provides tools for monitoring, maintenance, and data management.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import asyncio

from app.core.graphiti_manager import graphiti_manager
from app.core.graphiti_cache import graphiti_cache
from app.core.graphiti_index_manager import GraphitiIndexManager
from app.core.graphiti_monitoring import graphiti_monitor
from app.core.graphiti_data_loader import GraphitiDataLoader
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/graphiti-admin", tags=["Graphiti Admin"])

class IndexStatusRequest(BaseModel):
    """Request for index status"""
    analyze_usage: bool = Field(True, description="Whether to analyze index usage")

class DataLoadRequest(BaseModel):
    """Request for data loading"""
    source_type: str = Field(..., description="Source type: csv, json")
    source_path: str = Field(..., description="Path to data file")
    entity_type: str = Field(..., description="Entity type: guest, booking, room, staff, service")
    create_relationships: bool = Field(True, description="Whether to create relationships")

class ExportRequest(BaseModel):
    """Request for data export"""
    output_path: str = Field(..., description="Output file path")
    include_relationships: bool = Field(True, description="Include relationships in export")

class HealthStatusResponse(BaseModel):
    """Health status response"""
    status: str
    status_level: str
    success_rate: float
    average_duration_ms: float
    cache_hit_rate: float
    total_operations: int
    recommendations: List[str]

class PerformanceSummaryResponse(BaseModel):
    """Performance summary response"""
    time_period_hours: int
    total_operations: int
    successful_operations: int
    failed_operations: int
    success_rate: float
    average_duration_ms: float
    p50_duration_ms: float
    p95_duration_ms: float
    p99_duration_ms: float
    cache_hit_rate: float
    operation_counts: Dict[str, int]
    error_counts: Dict[str, int]
    avg_durations_by_type: Dict[str, float]
    slow_operations: List[Dict[str, Any]]

@router.get("/health")
async def get_health_status() -> HealthStatusResponse:
    """Get Graphiti system health status"""
    try:
        health_status = graphiti_monitor.get_health_status()
        return HealthStatusResponse(**health_status)
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@router.get("/performance")
async def get_performance_summary(hours: int = 24) -> PerformanceSummaryResponse:
    """Get performance summary for the last N hours"""
    try:
        summary = graphiti_monitor.get_performance_summary(hours)
        return PerformanceSummaryResponse(**summary)
    except Exception as e:
        logger.error(f"Performance summary failed: {e}")
        raise HTTPException(status_code=500, detail=f"Performance summary failed: {str(e)}")

@router.get("/trends")
async def get_operation_trends(days: int = 7) -> Dict[str, Any]:
    """Get operation trends over time"""
    try:
        trends = graphiti_monitor.get_operation_trends(days)
        return trends
    except Exception as e:
        logger.error(f"Trends analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Trends analysis failed: {str(e)}")

@router.get("/slow-operations")
async def get_slow_operations(limit: int = 10) -> List[Dict[str, Any]]:
    """Get the slowest operations"""
    try:
        slow_ops = graphiti_monitor.get_top_slow_operations(limit)
        return slow_ops
    except Exception as e:
        logger.error(f"Slow operations query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Slow operations query failed: {str(e)}")

@router.get("/errors")
async def get_error_analysis(hours: int = 24) -> Dict[str, Any]:
    """Get error analysis"""
    try:
        error_analysis = graphiti_monitor.get_error_analysis(hours)
        return error_analysis
    except Exception as e:
        logger.error(f"Error analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Error analysis failed: {str(e)}")

@router.get("/cache/stats")
async def get_cache_stats() -> Dict[str, Any]:
    """Get cache statistics"""
    try:
        return graphiti_cache.get_cache_stats()
    except Exception as e:
        logger.error(f"Cache stats query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Cache stats query failed: {str(e)}")

@router.post("/cache/clear")
async def clear_cache() -> Dict[str, Any]:
    """Clear all cache entries"""
    try:
        success = await graphiti_cache.clear_all()
        return {"success": success, "message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Cache clear failed: {e}")
        raise HTTPException(status_code=500, detail=f"Cache clear failed: {str(e)}")

@router.post("/indexes/create")
async def create_indexes() -> Dict[str, Any]:
    """Create all necessary indexes"""
    try:
        index_manager = GraphitiIndexManager(graphiti_manager.neo4j_manager)
        success = await index_manager.create_all_indexes()
        
        return {
            "success": success,
            "message": "Indexes created successfully" if success else "Index creation failed",
            "index_count": len(index_manager.indexes_created) if success else 0
        }
    except Exception as e:
        logger.error(f"Index creation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Index creation failed: {str(e)}")

@router.post("/indexes/drop")
async def drop_indexes() -> Dict[str, Any]:
    """Drop all indexes (for testing/migration)"""
    try:
        index_manager = GraphitiIndexManager(graphiti_manager.neo4j_manager)
        success = await index_manager.drop_all_indexes()
        
        return {
            "success": success,
            "message": "Indexes dropped successfully" if success else "Index drop failed"
        }
    except Exception as e:
        logger.error(f"Index drop failed: {e}")
        raise HTTPException(status_code=500, detail=f"Index drop failed: {str(e)}")

@router.post("/indexes/analyze")
async def analyze_indexes() -> Dict[str, Any]:
    """Analyze index usage and performance"""
    try:
        index_manager = GraphitiIndexManager(graphiti_manager.neo4j_manager)
        analysis = await index_manager.analyze_index_usage()
        
        return analysis
    except Exception as e:
        logger.error(f"Index analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Index analysis failed: {str(e)}")

@router.post("/data/load")
async def load_data(request: DataLoadRequest) -> Dict[str, Any]:
    """Load data into Graphiti knowledge graph"""
    try:
        data_loader = GraphitiDataLoader(graphiti_manager)
        
        if request.source_type.lower() == "csv":
            result = await data_loader.load_from_csv(request.source_path, request.entity_type)
        elif request.source_type.lower() == "json":
            result = await data_loader.load_from_json(request.source_path)
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported source type: {request.source_type}")
        
        # Create relationships if requested
        if request.create_relationships and "loaded_count" in result and result["loaded_count"] > 0:
            await data_loader.create_relationships()
            result["relationships_created"] = True
        
        return result
    except Exception as e:
        logger.error(f"Data loading failed: {e}")
        raise HTTP_status_code=500, detail=f"Data loading failed: {str(e)}")

@router.post("/data/export")
async def export_data(request: ExportRequest) -> Dict[str, Any]:
    """Export Graphiti data to file"""
    try:
        data_loader = GraphitiDataLoader(graphiti_manager)
        result = await data_loader.export_to_json(request.output_path)
        
        return result
    except Exception as e:
        logger.error(f"Data export failed: {e}")
        raise HTTPException(status_code=500, detail=f"Data export failed: {str(e)}")

@router.get("/data/stats")
async def get_data_stats() -> Dict[str, Any]:
    """Get data statistics"""
    try:
        data_loader = GraphitiDataLoader(graphiti_manager)
        
        return {
            "total_entities": len(data_loader.loaded_entities),
            "total_relationships": len(data_loader.loaded_relationships),
            "entity_types": list(set(e["type"] for e in data_loader.loaded_entities)),
            "relationship_types": list(set(r["type"] for r in data_loader.loaded_relationships)),
            "last_loaded": data_loader.last_loaded if hasattr(data_loader, 'last_loaded') else None
        }
    except Exception as e:
        logger.error(f"Data stats query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Data stats query failed: {str(e)}")

@router.post("/monitoring/reset")
async def reset_monitoring() -> Dict[str, Any]:
    """Reset all monitoring metrics"""
    try:
        graphiti_monitor.reset_metrics()
        
        return {
            "success": True,
            "message": "Monitoring metrics reset successfully",
            "reset_time": graphiti_monitor.start_time.isoformat()
        }
    except Exception as e:
        logger.error(f"Monitoring reset failed: {e}")
        raise HTTPException(status_code=500, detail=f"Monitoring reset failed: {str(e)}")

@router.get("/monitoring/metrics")
async def get_monitoring_metrics() -> Dict[str, Any]:
    """Get detailed monitoring metrics"""
    try:
        return {
            "total_operations": len(graphiti_monitor.metrics_history),
            "operation_counts": dict(graphiti_monitor.operation_counts),
            "error_counts": dict(graphiti_monitor.error_counts),
            "cache_stats": graphiti_monitor.cache_stats,
            "performance_stats": {k: list(v) for k, v in graphiti_monitor.performance_stats.items()},
            "start_time": graphiti_monitor.start_time.isoformat(),
            "active_operations": len(getattr(graphiti_monitor, '_active_operations', {}))
        }
    except Exception as e:
        logger.error(f"Monitoring metrics query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Monitoring metrics query failed: {str(e)}")

# Background task for periodic health checks
@router.on_event("startup")
async def setup_health_monitoring():
    """Setup periodic health monitoring"""
    # This would be called on application startup
    logger.info("Graphiti health monitoring setup complete")

@router.post("/test/search")
async def test_search(query: str = "test query", limit: int = 5) -> Dict[str, Any]:
    """Test Graphiti search functionality"""
    try:
        if not graphiti_manager.available:
            return {"error": "Graphiti not available"}
        
        from app.core.graphiti_search_recipes import get_search_config_by_type
        
        search_config = get_search_config_by_type("hybrid", limit)
        results = await graphiti_manager.search(query, config=search_config)
        
        return {
            "success": True,
            "query": query,
            "results_count": len(results.nodes),
            "nodes": len(results.nodes),
            "edges": len(results.edges),
            "sample_nodes": [
                {
                    "name": node.name,
                    "type": _infer_entity_type(node),
                    "uuid": node.uuid
                }
                for node in results.nodes[:3]
            ]
        }
    except Exception as e:
        logger.error(f"Test search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Test search failed: {str(e)}")

def _infer_entity_type(node):
    """Infer entity type from node data"""
    if "room_number" in node.properties:
        return "room"
    elif "staff_id" in node.properties:
        return "staff"
    elif "booking_id" in node.properties:
        return "booking"
    elif "email" in node.properties:
        return "guest"
    else:
        return "unknown"