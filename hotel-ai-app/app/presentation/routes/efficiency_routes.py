from fastapi import APIRouter, HTTPException, Depends, Query, Path
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from pydantic import BaseModel

from app.domain.services.staff_scheduling_service import StaffSchedulingService, SchedulingOptimizationResult
from app.application.analytics.staff_performance_analytics import StaffPerformanceAnalytics, EmployeePerformance, DepartmentPerformance
from app.infrastructure.business_tools.staff_optimization_tool import StaffOptimizationTool, OptimizationResult, StaffingTask, TaskType, TaskPriority
from app.domain.services.inventory_management_service import InventoryManagementService, InventoryForecast, ReorderPoint, AssetLifecycle, CostOptimization
from app.application.analytics.cost_optimization_analytics import CostOptimizationAnalytics, CostTrend, EnergyConsumption, VendorPerformance
from app.application.workflows.guest_processing_workflow import GuestProcessingWorkflow, GuestProcessingSession, UpsellOffer, AutomationTrigger
from app.domain.services.dynamic_pricing_service import DynamicPricingService, PricingRecommendation, RevenueOptimization
from app.domain.services.department_coordination_service import DepartmentCoordinationService, CoordinationRequest, ResourceSharing, CollaborationOpportunity, DepartmentBottleneck
from app.domain.services.service_registry import ServiceRegistry


# Create router
router = APIRouter(prefix="/api/efficiency", tags=["operational-efficiency"])


# Phase 1: Staff Management & Scheduling Endpoints
@router.get("/staff-scheduling/{department_id}/optimize", response_model=SchedulingOptimizationResult)
async def optimize_staff_schedule(
    department_id: str = Path(..., description="Department ID"),
    start_date: datetime = Query(..., description="Start date for scheduling"),
    days_ahead: int = Query(7, description="Number of days to schedule ahead"),
    service_registry: ServiceRegistry = Depends()
):
    """Optimize staff scheduling for a department"""
    
    try:
        scheduling_service = await service_registry.get_service("StaffSchedulingService")
        if not scheduling_service:
            raise HTTPException(status_code=503, detail="Staff scheduling service not available")
        
        result = await scheduling_service.optimize_schedule(department_id, start_date, days_ahead)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scheduling optimization failed: {str(e)}")


@router.get("/staff-performance/employee/{employee_id}", response_model=EmployeePerformance)
async def get_employee_performance(
    employee_id: str = Path(..., description="Employee ID"),
    days_back: int = Query(30, description="Days back for performance analysis"),
    service_registry: ServiceRegistry = Depends()
):
    """Get performance analysis for individual employee"""
    
    try:
        analytics_service = await service_registry.get_service("StaffPerformanceAnalytics")
        if not analytics_service:
            raise HTTPException(status_code=503, detail="Staff performance analytics service not available")
        
        performance = await analytics_service.analyze_employee_performance(employee_id, days_back)
        return performance
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Employee performance analysis failed: {str(e)}")


@router.get("/staff-performance/department/{department_id}", response_model=DepartmentPerformance)
async def get_department_performance(
    department_id: str = Path(..., description="Department ID"),
    days_back: int = Query(30, description="Days back for performance analysis"),
    service_registry: ServiceRegistry = Depends()
):
    """Get performance analysis for department"""
    
    try:
        analytics_service = await service_registry.get_service("StaffPerformanceAnalytics")
        if not analytics_service:
            raise HTTPException(status_code=503, detail="Staff performance analytics service not available")
        
        performance = await analytics_service.analyze_department_performance(department_id, days_back)
        return performance
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Department performance analysis failed: {str(e)}")


@router.post("/staff-optimization/tasks/optimize", response_model=OptimizationResult)
async def optimize_task_assignment(
    tasks: List[StaffingTask],
    department_id: Optional[str] = Query(None, description="Department ID filter"),
    service_registry: ServiceRegistry = Depends()
):
    """Optimize task assignment across staff"""
    
    try:
        optimization_tool = await service_registry.get_service("StaffOptimizationTool")
        if not optimization_tool:
            raise HTTPException(status_code=503, detail="Staff optimization tool not available")
        
        result = await optimization_tool.optimize_task_assignment(tasks, department_id)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Task optimization failed: {str(e)}")


@router.get("/staff-optimization/workload/{department_id}/balance")
async def balance_workload(
    department_id: str = Path(..., description="Department ID"),
    target_utilization: float = Query(0.8, description="Target utilization rate (0-1)"),
    service_registry: ServiceRegistry = Depends()
):
    """Balance workload across department employees"""
    
    try:
        optimization_tool = await service_registry.get_service("StaffOptimizationTool")
        if not optimization_tool:
            raise HTTPException(status_code=503, detail="Staff optimization tool not available")
        
        result = await optimization_tool.balance_workload(department_id, target_utilization)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workload balancing failed: {str(e)}")


@router.get("/staff-optimization/shift-coverage/{department_id}")
async def optimize_shift_coverage(
    department_id: str = Path(..., description="Department ID"),
    date_range_start: datetime = Query(..., description="Start date for coverage analysis"),
    date_range_end: datetime = Query(..., description="End date for coverage analysis"),
    service_registry: ServiceRegistry = Depends()
):
    """Optimize shift coverage based on demand patterns"""
    
    try:
        optimization_tool = await service_registry.get_service("StaffOptimizationTool")
        if not optimization_tool:
            raise HTTPException(status_code=503, detail="Staff optimization tool not available")
        
        result = await optimization_tool.optimize_shift_coverage(department_id, date_range_start, date_range_end)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Shift coverage optimization failed: {str(e)}")


# Phase 2: Inventory & Resource Management Endpoints
@router.get("/inventory/forecast", response_model=List[InventoryForecast])
async def predict_inventory_needs(
    inventory_type: Optional[str] = Query(None, description="Inventory type filter"),
    forecast_days: int = Query(30, description="Days to forecast ahead"),
    service_registry: ServiceRegistry = Depends()
):
    """Predict inventory needs using AI forecasting"""
    
    try:
        inventory_service = await service_registry.get_service("InventoryManagementService")
        if not inventory_service:
            raise HTTPException(status_code=503, detail="Inventory management service not available")
        
        result = await inventory_service.predict_inventory_needs(
            inventory_type, forecast_days
        )
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inventory forecasting failed: {str(e)}")


@router.get("/inventory/reorder-points", response_model=List[ReorderPoint])
async def optimize_reorder_points(service_registry: ServiceRegistry = Depends()):
    """Get optimized reorder points for all inventory items"""
    
    try:
        inventory_service = await service_registry.get_service("InventoryManagementService")
        if not inventory_service:
            raise HTTPException(status_code=503, detail="Inventory management service not available")
        
        result = await inventory_service.optimize_reorder_points()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reorder point optimization failed: {str(e)}")


@router.get("/inventory/assets/lifecycle", response_model=List[AssetLifecycle])
async def track_asset_lifecycles(service_registry: ServiceRegistry = Depends()):
    """Track and analyze asset lifecycles"""
    
    try:
        inventory_service = await service_registry.get_service("InventoryManagementService")
        if not inventory_service:
            raise HTTPException(status_code=503, detail="Inventory management service not available")
        
        result = await inventory_service.track_asset_lifecycles()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Asset lifecycle tracking failed: {str(e)}")


@router.get("/inventory/cost-optimization", response_model=List[CostOptimization])
async def optimize_costs(service_registry: ServiceRegistry = Depends()):
    """Identify cost optimization opportunities"""
    
    try:
        inventory_service = await service_registry.get_service("InventoryManagementService")
        if not inventory_service:
            raise HTTPException(status_code=503, detail="Inventory management service not available")
        
        result = await inventory_service.optimize_costs()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cost optimization failed: {str(e)}")


@router.get("/inventory/reorder-suggestions")
async def get_automated_reorder_suggestions(service_registry: ServiceRegistry = Depends()):
    """Get automated reorder suggestions"""
    
    try:
        inventory_service = await service_registry.get_service("InventoryManagementService")
        if not inventory_service:
            raise HTTPException(status_code=503, detail="Inventory management service not available")
        
        result = await inventory_service.generate_automated_reorder_suggestions()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reorder suggestions failed: {str(e)}")


@router.get("/inventory/waste-analysis")
async def analyze_waste_patterns(service_registry: ServiceRegistry = Depends()):
    """Analyze waste patterns and reduction opportunities"""
    
    try:
        inventory_service = await service_registry.get_service("InventoryManagementService")
        if not inventory_service:
            raise HTTPException(status_code=503, detail="Inventory management service not available")
        
        result = await inventory_service.analyze_waste_patterns()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Waste analysis failed: {str(e)}")


# Cost Analytics Endpoints
@router.get("/analytics/cost-trends", response_model=List[CostTrend])
async def analyze_cost_trends(
    months_back: int = Query(12, description="Months back for trend analysis"),
    forecast_months: int = Query(3, description="Months to forecast ahead"),
    service_registry: ServiceRegistry = Depends()
):
    """Analyze cost trends with forecasting"""
    
    try:
        cost_analytics = await service_registry.get_service("CostOptimizationAnalytics")
        if not cost_analytics:
            raise HTTPException(status_code=503, detail="Cost optimization analytics service not available")
        
        result = await cost_analytics.analyze_cost_trends(months_back, forecast_months)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cost trend analysis failed: {str(e)}")


@router.get("/analytics/energy-consumption", response_model=List[EnergyConsumption])
async def analyze_energy_consumption(service_registry: ServiceRegistry = Depends()):
    """Analyze energy consumption across departments"""
    
    try:
        cost_analytics = await service_registry.get_service("CostOptimizationAnalytics")
        if not cost_analytics:
            raise HTTPException(status_code=503, detail="Cost optimization analytics service not available")
        
        result = await cost_analytics.analyze_energy_consumption()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Energy consumption analysis failed: {str(e)}")


@router.get("/analytics/vendor-performance", response_model=List[VendorPerformance])
async def analyze_vendor_performance(service_registry: ServiceRegistry = Depends()):
    """Analyze vendor performance and identify cost reduction opportunities"""
    
    try:
        cost_analytics = await service_registry.get_service("CostOptimizationAnalytics")
        if not cost_analytics:
            raise HTTPException(status_code=503, detail="Cost optimization analytics service not available")
        
        result = await cost_analytics.analyze_vendor_performance()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Vendor performance analysis failed: {str(e)}")


@router.get("/analytics/comprehensive-report")
async def generate_comprehensive_optimization_report(service_registry: ServiceRegistry = Depends()):
    """Generate comprehensive cost optimization report"""
    
    try:
        cost_analytics = await service_registry.get_service("CostOptimizationAnalytics")
        if not cost_analytics:
            raise HTTPException(status_code=503, detail="Cost optimization analytics service not available")
        
        result = await cost_analytics.generate_comprehensive_optimization_report()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comprehensive report generation failed: {str(e)}")


# Phase 3: Advanced Automation Workflows Endpoints
@router.post("/automation/guest-processing/arrival", response_model=GuestProcessingSession)
async def process_guest_arrival(
    guest_id: str = Query(..., description="Guest ID"),
    reservation_id: str = Query(..., description="Reservation ID"),
    trigger: AutomationTrigger = Query(AutomationTrigger.GUEST_ARRIVAL, description="Processing trigger"),
    service_registry: ServiceRegistry = Depends()
):
    """Process guest arrival through automated workflow"""
    
    try:
        guest_workflow = await service_registry.get_service("GuestProcessingWorkflow")
        if not guest_workflow:
            raise HTTPException(status_code=503, detail="Guest processing workflow service not available")
        
        result = await guest_workflow.process_guest_arrival(guest_id, reservation_id, trigger)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Guest arrival processing failed: {str(e)}")


@router.post("/automation/guest-processing/online-checkin", response_model=GuestProcessingSession)
async def process_online_checkin(
    guest_id: str = Query(..., description="Guest ID"),
    reservation_id: str = Query(..., description="Reservation ID"),
    service_registry: ServiceRegistry = Depends()
):
    """Process online check-in with self-service automation"""
    
    try:
        guest_workflow = await service_registry.get_service("GuestProcessingWorkflow")
        if not guest_workflow:
            raise HTTPException(status_code=503, detail="Guest processing workflow service not available")
        
        result = await guest_workflow.process_online_checkin(guest_id, reservation_id)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Online check-in processing failed: {str(e)}")


@router.post("/automation/guest-processing/self-service-kiosk", response_model=GuestProcessingSession)
async def process_self_service_kiosk(
    guest_id: str = Query(..., description="Guest ID"),
    reservation_id: str = Query(..., description="Reservation ID"),
    kiosk_data: Dict[str, Any] = ...,
    service_registry: ServiceRegistry = Depends()
):
    """Process guest through self-service kiosk"""
    
    try:
        guest_workflow = await service_registry.get_service("GuestProcessingWorkflow")
        if not guest_workflow:
            raise HTTPException(status_code=503, detail="Guest processing workflow service not available")
        
        result = await guest_workflow.process_self_service_kiosk(guest_id, reservation_id, kiosk_data)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Self-service kiosk processing failed: {str(e)}")


@router.get("/automation/guest-processing/offers/{guest_id}", response_model=List[UpsellOffer])
async def generate_personalized_offers(
    guest_id: str = Path(..., description="Guest ID"),
    reservation_id: str = Query(..., description="Reservation ID"),
    service_registry: ServiceRegistry = Depends()
):
    """Generate personalized upsell and service offers"""
    
    try:
        guest_workflow = await service_registry.get_service("GuestProcessingWorkflow")
        if not guest_workflow:
            raise HTTPException(status_code=503, detail="Guest processing workflow service not available")
        
        result = await guest_workflow.generate_personalized_offers(guest_id, reservation_id)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Personalized offers generation failed: {str(e)}")


@router.post("/automation/guest-processing/checkout/{guest_id}")
async def process_guest_checkout(
    guest_id: str = Path(..., description="Guest ID"),
    reservation_id: str = Query(..., description="Reservation ID"),
    service_registry: ServiceRegistry = Depends()
):
    """Automated guest checkout processing"""
    
    try:
        guest_workflow = await service_registry.get_service("GuestProcessingWorkflow")
        if not guest_workflow:
            raise HTTPException(status_code=503, detail="Guest processing workflow service not available")
        
        result = await guest_workflow.process_guest_checkout(guest_id, reservation_id)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Guest checkout processing failed: {str(e)}")


@router.get("/automation/dynamic-pricing/recommendations", response_model=List[PricingRecommendation])
async def optimize_room_rates(
    room_types: Optional[List[str]] = Query(None, description="Room types to optimize"),
    date_range: int = Query(30, description="Days ahead for optimization"),
    service_registry: ServiceRegistry = Depends()
):
    """Generate AI-powered pricing recommendations"""
    
    try:
        pricing_service = await service_registry.get_service("DynamicPricingService")
        if not pricing_service:
            raise HTTPException(status_code=503, detail="Dynamic pricing service not available")
        
        result = await pricing_service.optimize_room_rates(room_types, date_range)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dynamic pricing optimization failed: {str(e)}")


@router.get("/automation/dynamic-pricing/competitor-analysis")
async def monitor_competitor_pricing(service_registry: ServiceRegistry = Depends()):
    """Monitor and analyze competitor pricing"""
    
    try:
        pricing_service = await service_registry.get_service("DynamicPricingService")
        if not pricing_service:
            raise HTTPException(status_code=503, detail="Dynamic pricing service not available")
        
        result = await pricing_service.monitor_competitor_pricing()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Competitor pricing analysis failed: {str(e)}")


@router.get("/automation/dynamic-pricing/revenue-optimization", response_model=List[RevenueOptimization])
async def optimize_revenue(
    date_range: int = Query(90, description="Days ahead for optimization"),
    service_registry: ServiceRegistry = Depends()
):
    """Generate revenue optimization recommendations"""
    
    try:
        pricing_service = await service_registry.get_service("DynamicPricingService")
        if not pricing_service:
            raise HTTPException(status_code=503, detail="Dynamic pricing service not available")
        
        result = await pricing_service.optimize_revenue(date_range)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Revenue optimization failed: {str(e)}")


# Phase 4: Cross-Departmental Coordination Endpoints
@router.post("/coordination/requests", response_model=CoordinationRequest)
async def create_coordination_request(
    request_data: Dict[str, Any],
    service_registry: ServiceRegistry = Depends()
):
    """Create cross-departmental coordination request"""
    
    try:
        coordination_service = await service_registry.get_service("DepartmentCoordinationService")
        if not coordination_service:
            raise HTTPException(status_code=503, detail="Department coordination service not available")
        
        result = await coordination_service.create_coordination_request(request_data)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Coordination request creation failed: {str(e)}")


@router.get("/coordination/resource-sharing", response_model=List[ResourceSharing])
async def optimize_resource_sharing(service_registry: ServiceRegistry = Depends()):
    """Identify and optimize resource sharing opportunities"""
    
    try:
        coordination_service = await service_registry.get_service("DepartmentCoordinationService")
        if not coordination_service:
            raise HTTPException(status_code=503, detail="Department coordination service not available")
        
        result = await coordination_service.optimize_resource_sharing()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Resource sharing optimization failed: {str(e)}")


@router.get("/coordination/bottlenecks", response_model=List[DepartmentBottleneck])
async def detect_and_resolve_bottlenecks(service_registry: ServiceRegistry = Depends()):
    """Detect operational bottlenecks and suggest resolutions"""
    
    try:
        coordination_service = await service_registry.get_service("DepartmentCoordinationService")
        if not coordination_service:
            raise HTTPException(status_code=503, detail="Department coordination service not available")
        
        result = await coordination_service.detect_and_resolve_bottlenecks()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Bottleneck detection failed: {str(e)}")


@router.get("/coordination/collaboration-opportunities", response_model=List[CollaborationOpportunity])
async def identify_collaboration_opportunities(service_registry: ServiceRegistry = Depends()):
    """Identify potential collaboration opportunities between departments"""
    
    try:
        coordination_service = await service_registry.get_service("DepartmentCoordinationService")
        if not coordination_service:
            raise HTTPException(status_code=503, detail="Department coordination service not available")
        
        result = await coordination_service.identify_collaboration_opportunities()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Collaboration opportunity identification failed: {str(e)}")


@router.post("/coordination/emergency-response/{emergency_type}")
async def manage_emergency_response(
    emergency_type: str = Path(..., description="Type of emergency"),
    emergency_details: Dict[str, Any] = ...,
    service_registry: ServiceRegistry = Depends()
):
    """Manage coordinated emergency response across departments"""
    
    try:
        coordination_service = await service_registry.get_service("DepartmentCoordinationService")
        if not coordination_service:
            raise HTTPException(status_code=503, detail="Department coordination service not available")
        
        result = await coordination_service.manage_emergency_response(emergency_type, emergency_details)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Emergency response management failed: {str(e)}")


@router.get("/coordination/dashboard")
async def generate_coordination_dashboard(service_registry: ServiceRegistry = Depends()):
    """Generate comprehensive coordination dashboard"""
    
    try:
        coordination_service = await service_registry.get_service("DepartmentCoordinationService")
        if not coordination_service:
            raise HTTPException(status_code=503, detail="Department coordination service not available")
        
        result = await coordination_service.generate_coordination_dashboard()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Coordination dashboard generation failed: {str(e)}")


# Overall Efficiency Dashboard
@router.get("/dashboard/overview")
async def get_efficiency_overview(service_registry: ServiceRegistry = Depends()):
    """Get overall operational efficiency overview"""
    
    try:
        overview = {
            "timestamp": datetime.now(),
            "phases": {
                "staff_management": {
                    "status": "ACTIVE",
                    "metrics": await _get_staff_metrics(service_registry)
                },
                "inventory_management": {
                    "status": "ACTIVE", 
                    "metrics": await _get_inventory_metrics(service_registry)
                },
                "automation_workflows": {
                    "status": "ACTIVE",
                    "metrics": await _get_automation_metrics(service_registry)
                },
                "department_coordination": {
                    "status": "ACTIVE",
                    "metrics": await _get_coordination_metrics(service_registry)
                }
            },
            "overall_kpis": await _calculate_overall_kpis(service_registry)
        }
        
        return overview
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Efficiency overview failed: {str(e)}")


# Helper functions for dashboard metrics
async def _get_staff_metrics(service_registry: ServiceRegistry) -> Dict[str, Any]:
    """Get staff management metrics"""
    
    try:
        analytics_service = await service_registry.get_service("StaffPerformanceAnalytics")
        if not analytics_service:
            return {"error": "Service not available"}
        
        insights = await analytics_service.get_performance_insights()
        return {
            "total_employees": len(insights.get("overall_insights", {}).get("top_performers", [])) + len(insights.get("overall_insights", {}).get("improvement_opportunities", [])),
            "top_performers": len(insights.get("overall_insights", {}).get("top_performers", [])),
            "improvement_needed": len(insights.get("overall_insights", {}).get("improvement_opportunities", [])),
            "recommendations_count": len(insights.get("overall_insights", {}).get("recommendations", []))
        }
        
    except Exception:
        return {"error": "Failed to get staff metrics"}


async def _get_inventory_metrics(service_registry: ServiceRegistry) -> Dict[str, Any]:
    """Get inventory management metrics"""
    
    try:
        inventory_service = await service_registry.get_service("InventoryManagementService")
        if not inventory_service:
            return {"error": "Service not available"}
        
        reorder_suggestions = await inventory_service.generate_automated_reorder_suggestions()
        waste_analysis = await inventory_service.analyze_waste_patterns()
        
        return {
            "urgent_reorders": len([r for r in reorder_suggestions if r.get("urgency") == "CRITICAL"]),
            "total_waste_value": waste_analysis.get("total_waste_value", 0),
            "high_waste_items": len(waste_analysis.get("high_waste_items", [])),
            "reduction_opportunities": len(waste_analysis.get("reduction_opportunities", []))
        }
        
    except Exception:
        return {"error": "Failed to get inventory metrics"}


async def _get_automation_metrics(service_registry: ServiceRegistry) -> Dict[str, Any]:
    """Get automation workflows metrics"""
    
    try:
        pricing_service = await service_registry.get_service("DynamicPricingService")
        if not pricing_service:
            return {"error": "Service not available"}
        
        recommendations = await pricing_service.optimize_room_rates()
        revenue_optimizations = await pricing_service.optimize_revenue(30)
        
        return {
            "active_pricing_recommendations": len(recommendations),
            "revenue_opportunities": len(revenue_optimizations),
            "potential_revenue_lift": sum(r.revenue_lift for r in revenue_optimizations[:10]),
            "automation_coverage": 0.85  # Would be calculated from actual data
        }
        
    except Exception:
        return {"error": "Failed to get automation metrics"}


async def _get_coordination_metrics(service_registry: ServiceRegistry) -> Dict[str, Any]:
    """Get department coordination metrics"""
    
    try:
        coordination_service = await service_registry.get_service("DepartmentCoordinationService")
        if not coordination_service:
            return {"error": "Service not available"}
        
        dashboard = await coordination_service.generate_coordination_dashboard()
        
        return {
            "active_requests": len(dashboard.get("active_requests", [])),
            "resource_sharing_opportunities": dashboard.get("resource_sharing_status", {}).get("active_shares", 0),
            "active_bottlenecks": dashboard.get("bottleneck_status", {}).get("active_bottlenecks", 0),
            "collaboration_opportunities": dashboard.get("collaboration_opportunities", {}).get("total_opportunities", 0)
        }
        
    except Exception:
        return {"error": "Failed to get coordination metrics"}


async def _calculate_overall_kpis(service_registry: ServiceRegistry) -> Dict[str, Any]:
    """Calculate overall efficiency KPIs"""
    
    # Get individual phase metrics
    staff_metrics = await _get_staff_metrics(service_registry)
    inventory_metrics = await _get_inventory_metrics(service_registry)
    automation_metrics = await _get_automation_metrics(service_registry)
    coordination_metrics = await _get_coordination_metrics(service_registry)
    
    # Calculate overall efficiency score (simplified)
    phase_scores = []
    
    if "error" not in staff_metrics:
        staff_score = (staff_metrics.get("top_performers", 0) / max(staff_metrics.get("total_employees", 1), 1)) * 100
        phase_scores.append(staff_score)
    
    if "error" not in automation_metrics:
        automation_score = automation_metrics.get("automation_coverage", 50)
        phase_scores.append(automation_score)
    
    overall_efficiency = np.mean(phase_scores) if phase_scores else 0
    
    return {
        "overall_efficiency_score": overall_efficiency,
        "cost_savings_potential": inventory_metrics.get("total_waste_value", 0) + automation_metrics.get("potential_revenue_lift", 0),
        "optimization_opportunities": (
            staff_metrics.get("improvement_needed", 0) +
            inventory_metrics.get("high_waste_items", 0) +
            coordination_metrics.get("active_bottlenecks", 0)
        ),
        "automation_level": automation_metrics.get("automation_coverage", 0) * 100,
        "collaboration_score": max(0, 100 - coordination_metrics.get("active_bottlenecks", 0) * 10)
    }