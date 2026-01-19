# app/services/saga_integration_examples.py
"""
Saga Integration Examples - Demonstrates enhanced pricing and saga pattern usage
Shows how to use the new business service layer with saga orchestration
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from app.services.base.service_registry import (
    initialize_services, 
    get_pricing_service,
    get_reservation_service,
    cleanup_services
)
from app.services.pricing.enhanced_pricing_service import EnhancedPricingService
from app.saga.core.saga_orchestrator import SagaOrchestrator
from app.saga.sagas.create_reservation_saga import CreateReservationSaga
from app.erp_adapters import get_erp_adapter
from app.core.neo4j_db import neo4j_manager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SagaIntegrationExamples:
    """Examples demonstrating saga integration with enhanced pricing"""
    
    def __init__(self):
        self.erp_adapter = None
        self.saga_orchestrator = None
        self.pricing_service = None
        self.reservation_service = None
    
    async def setup(self):
        """Setup all services and dependencies"""
        logger.info("Setting up saga integration example...")
        
        # Initialize service registry
        success = await initialize_services()
        if not success:
            raise Exception("Failed to initialize services")
        
        # Get service instances
        self.erp_adapter = get_erp_adapter()
        self.saga_orchestrator = SagaOrchestrator(neo4j_manager)
        self.pricing_service = await get_pricing_service()
        self.reservation_service = await get_reservation_service()
        
        logger.info("All services initialized successfully")
    
    async def example_enhanced_pricing(self):
        """Example: Enhanced pricing with analytics integration"""
        print("\n=== Enhanced Pricing Example ===")
        
        try:
            # Use enhanced pricing service
            pricing_service = EnhancedPricingService()
            
            # Calculate revenue opportunities
            room_data = [
                {
                    "room_id": "101",
                    "room_type": "deluxe",
                    "rate_per_night": 150.0,
                    "occupancy_rate": 0.85,
                    "reviews_score": 4.2
                },
                {
                    "room_id": "102",
                    "room_type": "standard",
                    "rate_per_night": 100.0,
                    "occupancy_rate": 0.65,
                    "reviews_score": 4.8
                }
            ]
            
            revenue_opportunities = await pricing_service.calculate_revenue_opportunities(room_data)
            
            print(f"Revenue Opportunities Analysis:")
            print(f"  Total Rooms Analyzed: {revenue_opportunities['total_rooms_analyzed']}")
            print(f"  Current Annual Revenue: ${revenue_opportunities['current_annual_revenue']:,.2f}")
            print(f"  Optimized Annual Revenue: ${revenue_opportunities['optimized_annual_revenue']:,.2f}")
            print(f"  Potential Increase: ${revenue_opportunities['total_potential_increase']:,.2f}")
            print(f"  Increase Percentage: {revenue_opportunities['revenue_increase_percentage']:.1f}%")
            
            # Show per-room opportunities
            for room_op in revenue_opportunities['room_opportunities']:
                print(f"  Room {room_op['room_id']}:")
                print(f"    Current Rate: ${room_op['current_rate']}")
                print(f"    Suggested Rate: ${room_op['suggested_rate']}")
                print(f"    Potential Revenue Impact: {room_op['potential_revenue_increase']:.1f}%")
            
            return revenue_opportunities
            
        except Exception as e:
            logger.error(f"Enhanced pricing example failed: {str(e)}")
            return None
    
    async def example_competitive_pricing(self):
        """Example: Competitive pricing analysis"""
        print("\n=== Competitive Pricing Example ===")
        
        try:
            pricing_service = EnhancedPricingService()
            
            # Calculate competitive pricing
            competitive_result = await pricing_service.calculate_competitive_pricing(
                room_type="deluxe",
                current_rate=150.0
            )
            
            print(f"Competitive Pricing Analysis:")
            print(f"  Current Rate: ${competitive_result.current_rate}")
            print(f"  Suggested Rate: ${competitive_result.suggested_rate}")
            print(f"  Adjustment: {competitive_result.adjustment_percentage:+.1f}%")
            print(f"  Strategy: {competitive_result.strategy.value}")
            print(f"  Confidence: {competitive_result.confidence:.1%}")
            print(f"  Expected Revenue Impact: {competitive_result.expected_revenue_impact:+.1f}%")
            print(f"  Reasoning:")
            for reason in competitive_result.reasoning:
                print(f"    - {reason}")
            
            return competitive_result
            
        except Exception as e:
            logger.error(f"Competitive pricing example failed: {str(e)}")
            return None
    
    async def example_saga_reservation_creation(self):
        """Example: Saga-based reservation creation"""
        print("\n=== Saga Reservation Creation Example ===")
        
        try:
            # Create saga definition
            saga = CreateReservationSaga(
                erp_adapter=self.erp_adapter,
                pricing_service=self.pricing_service
            )
            
            # Register compensation actions
            saga.register_compensation_actions(self.saga_orchestrator)
            
            # Prepare reservation data
            reservation_data = {
                "guest_name": "John Doe",
                "guest_email": "john.doe@example.com",
                "guest_phone": "+1234567890",
                "room_type": "deluxe",
                "checkin_date": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d"),
                "checkout_date": (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d"),
                "adults": 2,
                "children": 1,
                "special_requests": "Late checkout requested",
                "promotional_code": "SUMMER2024"
            }
            
            # Execute saga
            saga_result = await self.saga_orchestrator.execute_saga(
                saga, reservation_data, {"source": "saga_example"}
            )
            
            print(f"Saga Execution Result:")
            print(f"  Transaction ID: {saga_result['transaction_id']}")
            print(f"  Status: {saga_result['status']}")
            print(f"  Progress: {saga_result['result']['progress_percentage']:.1f}%")
            print(f"  Total Steps: {saga_result['result']['total_steps']}")
            print(f"  Completed Steps: {saga_result['result']['completed_steps']}")
            
            # Show step details
            if "steps" in saga_result["result"]:
                print("  Step Details:")
                for step in saga_result["result"]["steps"]:
                    print(f"    {step['step_name']}: {step['status']}")
                    if step.get("error_message"):
                        print(f"      Error: {step['error_message']}")
            
            return saga_result
            
        except Exception as e:
            logger.error(f"Saga reservation example failed: {str(e)}")
            return None
    
    async def example_saga_compensation(self):
        """Example: Manual saga compensation"""
        print("\n=== Saga Compensation Example ===")
        
        try:
            # Get a saga to compensate (using a mock transaction ID)
            transaction_id = "mock-transaction-123"
            
            # Trigger manual compensation
            compensation_result = await self.saga_orchestrator.compensate_saga(
                transaction_id=transaction_id,
                reason="Manual test compensation"
            )
            
            print(f"Compensation Result:")
            print(f"  Transaction ID: {compensation_result['transaction_id']}")
            print(f"  Compensation Status: {compensation_result['compensation_result'].get('status', 'unknown')}")
            
            # Show compensation details
            if "compensation_results" in compensation_result["compensation_result"]:
                print("  Compensation Actions:")
                for comp in compensation_result["compensation_result"]["compensation_results"]:
                    print(f"    {comp['step_name']}: {'SUCCESS' if comp['success'] else 'FAILED'}")
                    if not comp["success"]:
                        print(f"      Error: {comp['error']}")
            
            return compensation_result
            
        except Exception as e:
            logger.error(f"Saga compensation example failed: {str(e)}")
            return None
    
    async def example_saga_monitoring(self):
        """Example: Saga monitoring and status checking"""
        print("\n=== Saga Monitoring Example ===")
        
        try:
            # Get status of all running sagas
            running_sagas = await self.saga_orchestrator.get_running_sagas()
            
            print(f"Running Sagas: {len(running_sagas)}")
            for saga in running_sagas:
                print(f"  Transaction: {saga['transaction_id']}")
                print(f"    Type: {saga['saga_type']}")
                print(f"    Status: {saga['status']}")
                print(f"    Progress: {saga['progress_percentage']:.1f}%")
                print(f"    Current Step: {saga['current_step']}")
            
            return running_sagas
            
        except Exception as e:
            logger.error(f"Saga monitoring example failed: {str(e)}")
            return None
    
    async def example_pricing_optimization(self):
        """Example: Advanced pricing optimization"""
        print("\n=== Pricing Optimization Example ===")
        
        try:
            pricing_service = EnhancedPricingService()
            
            # Get optimized pricing recommendations
            optimization_result = await pricing_service.get_optimized_pricing(
                room_type="deluxe",
                dates=[
                    (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d")
                    for i in range(1, 8)  # Next 7 days
                ],
                current_base_rate=150.0,
                optimization_goal="revenue"  # Can be "revenue", "occupancy", or "profit"
            )
            
            print(f"Pricing Optimization Analysis:")
            print(f"  Room Type: {optimization_result['room_type']}")
            print(f"  Optimization Goal: {optimization_result['optimization_goal']}")
            print(f"  Recommended Strategy: {optimization_result['recommended_strategy']}")
            print(f"  Recommended Rate: ${optimization_result['recommended_rate']}")
            print(f"  Confidence: {optimization_result['confidence']:.1%}")
            
            # Show all strategy comparisons
            if "all_strategies" in optimization_result:
                print("  Strategy Comparison:")
                for strategy in optimization_result["all_strategies"]:
                    print(f"    {strategy['strategy']}: ${strategy['recommended_rate']}")
                    print(f"      Confidence: {strategy['confidence']:.1%}")
            
            return optimization_result
            
        except Exception as e:
            logger.error(f"Pricing optimization example failed: {str(e)}")
            return None
    
    async def example_integrated_workflow(self):
        """Example: Complete integrated workflow with enhanced services"""
        print("\n=== Integrated Workflow Example ===")
        
        try:
            # Step 1: Enhanced pricing analysis
            print("Step 1: Analyzing pricing opportunities...")
            room_data = [{
                "room_id": "301",
                "room_type": "suite",
                "rate_per_night": 250.0,
                "occupancy_rate": 0.7,
                "reviews_score": 4.5
            }]
            
            revenue_analysis = await self.pricing_service.calculate_revenue_opportunities(room_data)
            
            # Step 2: Get competitive pricing
            print("Step 2: Getting competitive pricing...")
            competitive_analysis = await self.pricing_service.calculate_competitive_pricing(
                room_type="suite",
                current_rate=250.0
            )
            
            # Step 3: Create reservation with saga
            print("Step 3: Creating reservation with saga orchestration...")
            
            # Use optimized rate from competitive analysis
            optimized_rate = competitive_analysis.suggested_rate
            
            reservation_data = {
                "guest_name": "Premium Guest",
                "guest_email": "premium@example.com",
                "room_type": "suite",
                "checkin_date": (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d"),
                "checkout_date": (datetime.now() + timedelta(days=17)).strftime("%Y-%m-%d"),
                "adults": 2,
                "children": 0,
                "requested_rate": optimized_rate  # Use optimized rate
            }
            
            saga = CreateReservationSaga(
                erp_adapter=self.erp_adapter,
                pricing_service=self.pricing_service
            )
            saga.register_compensation_actions(self.saga_orchestrator)
            
            saga_result = await self.saga_orchestrator.execute_saga(
                saga, reservation_data
            )
            
            # Step 4: Generate comprehensive report
            print("Step 4: Generating comprehensive report...")
            
            workflow_result = {
                "pricing_analysis": {
                    "revenue_opportunity": revenue_analysis["total_potential_increase"],
                    "competitive_advantage": competitive_analysis.adjustment_percentage
                },
                "reservation_result": {
                    "transaction_id": saga_result["transaction_id"],
                    "status": saga_result["status"],
                    "applied_rate": optimized_rate
                },
                "workflow_efficiency": {
                    "total_steps": saga_result["result"]["total_steps"],
                    "successful_steps": saga_result["result"]["completed_steps"],
                    "success_rate": (saga_result["result"]["completed_steps"] / saga_result["result"]["total_steps"]) * 100
                }
            }
            
            print(f"Integrated Workflow Results:")
            print(f"  Pricing Analysis:")
            print(f"    Revenue Opportunity: +{workflow_result['pricing_analysis']['revenue_opportunity']:.1f}%")
            print(f"    Competitive Advantage: {workflow_result['pricing_analysis']['competitive_advantage']:+.1f}%")
            print(f"  Reservation Result:")
            print(f"    Transaction ID: {workflow_result['reservation_result']['transaction_id']}")
            print(f"    Status: {workflow_result['reservation_result']['status']}")
            print(f"    Applied Rate: ${workflow_result['reservation_result']['applied_rate']}")
            print(f"  Workflow Efficiency:")
            print(f"    Success Rate: {workflow_result['workflow_efficiency']['success_rate']:.1f}%")
            print(f"    Steps Completed: {workflow_result['workflow_efficiency']['successful_steps']}/{workflow_result['workflow_efficiency']['total_steps']}")
            
            return workflow_result
            
        except Exception as e:
            logger.error(f"Integrated workflow example failed: {str(e)}")
            return None

async def main():
    """Main function to run all saga integration examples"""
    print("Starting Saga Integration Examples...")
    
    examples = SagaIntegrationExamples()
    
    try:
        # Setup all services
        await examples.setup()
        
        # Run all examples
        await examples.example_enhanced_pricing()
        await examples.example_competitive_pricing()
        await examples.example_saga_reservation_creation()
        await examples.example_saga_compensation()
        await examples.example_saga_monitoring()
        await examples.example_pricing_optimization()
        await examples.example_integrated_workflow()
        
        print("\n=== All Examples Completed Successfully ===")
        
    except Exception as e:
        logger.error(f"Example execution failed: {str(e)}")
    
    finally:
        # Cleanup services
        print("Cleaning up services...")
        await cleanup_services()
        print("Services cleaned up successfully!")

if __name__ == "__main__":
    asyncio.run(main())