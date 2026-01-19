#!/usr/bin/env python3
"""
Simple test script for Hotel AI Virtualization System
Tests core functionality without external dependencies
"""

import asyncio
import sys
import os

# Add the mock-data-generator to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_virtualization_architecture():
    """Test virtualization architecture components"""
    print("🏨 Hotel AI Virtualization System Test")
    print("=" * 50)
    
    # Test 1: Virtual Data Architecture
    print("✅ Phase 1: Virtual Data Architecture")
    try:
        from virtualization.virtual_data_architecture import (
            VirtualizationConfig, VirtualizationScale, SimulationComplexity,
            VirtualAgent, VirtualGuest, AgentDepartment, GuestProfileType
        )
        
        # Create test configuration
        config = VirtualizationConfig(
            scale=VirtualizationScale.MEDIUM,
            complexity=SimulationComplexity.ADVANCED,
            time_acceleration=2.0
        )
        
        print(f"  ✓ Configuration: {config.scale.value} scale, {config.complexity.value} complexity")
        print(f"  ✓ Time acceleration: {config.time_acceleration}x")
        
        # Create test agent
        agent = VirtualAgent(
            id="test_agent_001",
            name="Test Agent",
            department=AgentDepartment.FRONT_OFFICE,
            skill_level=0.85,
            efficiency=0.90,
            coordination_score=0.8
        )
        
        print(f"  ✓ Virtual agent: {agent.name} ({agent.department.value})")
        
        # Create test guest
        guest = VirtualGuest(
            id="test_guest_001",
            name="Test Guest",
            profile_type=GuestProfileType.BUSINESS_TRAVELLER,
            satisfaction_level=0.8,
            loyalty_level="gold"
        )
        
        print(f"  ✓ Virtual guest: {guest.name} ({guest.profile_type.value})")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 2: Multi-Agent Coordination
    print("\n✅ Phase 2: Multi-Agent Coordination")
    try:
        from virtualization.multi_agent_coordination import (
            CoordinationManager, CoordinationTask, CoordinationStrategy
        )
        
        # Create coordination manager
        coord_manager = CoordinationManager(config)
        
        # Register test agent
        await coord_manager.register_agent(agent)
        
        print(f"  ✓ Agent registered: {agent.name}")
        
        # Create test task
        task = await coord_manager.create_coordination_task({
            "id": "test_task_001",
            "type": "guest_checkin",
            "priority": 3,
            "department": "front_office",
            "required_skills": ["customer_service"],
            "duration_minutes": 15
        })
        
        print(f"  ✓ Task created: {task.type}")
        
        # Assign task
        success = await coord_manager.assign_task(task.id)
        print(f"  ✓ Task assigned: {success}")
        
        # Complete task
        await coord_manager.complete_task(task.id)
        print(f"  ✓ Task completed: {task.id}")
        
        # Get metrics
        metrics = await coord_manager.get_coordination_metrics()
        print(f"  ✓ Coordination efficiency: {metrics.get('coordination_efficiency', 0):.2f}")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 3: Guest Interaction System
    print("\n✅ Phase 3: Guest Interaction System")
    try:
        from virtualization.guest_interaction_system import (
            GuestInteractionSimulator, ServiceRequest, BookingEvent
        )
        
        # Create guest simulator
        guest_sim = GuestInteractionSimulator(config)
        
        # Register test guest
        await guest_sim.register_guest(guest)
        print(f"  ✓ Guest registered: {guest.name}")
        
        # Simulate service request
        request = await guest_sim._simulate_service_request(guest, {})
        print(f"  ✓ Service request: {request.request_type}")
        
        # Process request
        await guest_sim.process_service_request(request.id, {"quality": 0.9})
        print(f"  ✓ Request processed: {request.id}")
        
        # Get analytics
        analytics = await guest_sim.get_interaction_analytics()
        print(f"  ✓ Total interactions: {analytics.get('total_interactions', 0)}")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 4: Simulation Dashboard
    print("\n✅ Phase 4: Simulation Dashboard")
    try:
        from virtualization.simulation_dashboard import (
            SimulationDashboard, SimulationScenario, ScenarioType
        )
        
        # Create dashboard
        dashboard = SimulationDashboard()
        await dashboard.initialize()
        print(f"  ✓ Dashboard initialized")
        
        # Create test scenario
        scenario_data = {
            "name": "Test Scenario",
            "description": "Testing scenario functionality",
            "scenario_type": "basic_operations",
            "scale": "small",
            "complexity": "intermediate"
        }
        
        scenario_id = await dashboard.create_scenario(scenario_data)
        print(f"  ✓ Scenario created: {scenario_id}")
        
        # Get dashboard overview
        overview = await dashboard.get_dashboard_overview()
        print(f"  ✓ Total scenarios: {overview['total_scenarios']}")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 5: Performance Metrics
    print("\n✅ Phase 5: Performance Metrics System")
    try:
        from virtualization.metrics_analysis import (
            MetricsCollector, MetricsAnalyzer, MetricCategory
        )
        
        # Create metrics collector
        metrics_collector = MetricsCollector()
        await metrics_collector.start_collection()
        print(f"  ✓ Metrics collection started")
        
        # Record test metrics
        await metrics_collector.record_metric("cpu_usage_percent", 75.5)
        await metrics_collector.record_metric("memory_usage_percent", 68.2)
        print(f"  ✓ Test metrics recorded")
        
        # Create analyzer
        analyzer = MetricsAnalyzer(metrics_collector)
        
        # Generate performance score
        score = await analyzer.generate_performance_score()
        print(f"  ✓ Performance score: {score['overall_score']:.2f}")
        
        # Stop collection
        await metrics_collector.stop_collection()
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 6: Time Acceleration
    print("\n✅ Phase 6: Time Acceleration & Replay")
    try:
        from virtualization.time_acceleration import (
            VirtualClock, TimeEvent, EventType, TimeMode
        )
        
        # Create virtual clock
        virtual_clock = VirtualClock()
        await virtual_clock.start(TimeMode.ACCELERATED, acceleration_factor=5.0)
        print(f"  ✓ Virtual clock started: {virtual_clock.time_mode.value}")
        
        # Start recording
        recording_id = await virtual_clock.start_recording("Test Recording", "Testing recording functionality")
        print(f"  ✓ Recording started: {recording_id}")
        
        # Record test event
        await virtual_clock.record_event(
            EventType.AGENT_ACTION, 
            "test_agent", 
            {"action": "test"}
        )
        print(f"  ✓ Event recorded")
        
        # Stop recording
        await virtual_clock.stop_recording()
        print(f"  ✓ Recording stopped")
        
        # Stop clock
        await virtual_clock.stop()
        print(f"  ✓ Virtual clock stopped")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 7: Integration Layer
    print("\n✅ Phase 7: Integration Layer")
    try:
        from virtualization.integration_layer import (
            VirtualizationOrchestrator, IntegrationConfig, IntegrationMode
        )
        
        # Create orchestrator
        orchestrator = VirtualizationOrchestrator(config=IntegrationConfig(
            mode=IntegrationMode.ISOLATED,
            event_integration=False
        ))
        
        await orchestrator.initialize(config)
        print(f"  ✓ Orchestrator initialized")
        
        # Create virtual environment
        env_result = await orchestrator.create_virtual_environment({
            "agent_count": 5,
            "guest_count": 10,
            "enable_coordination": True
        })
        
        print(f"  ✓ Virtual environment created: {env_result['environment_id']}")
        print(f"  ✓ Agents created: {env_result['agents_created']}")
        print(f"  ✓ Guests created: {env_result['guests_created']}")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    # Test 8: Main Engine
    print("\n✅ Phase 8: Main Virtualization Engine")
    try:
        from virtualization import HotelAIVirtualizationEngine
        
        # Create main engine
        engine = HotelAIVirtualizationEngine()
        await engine.initialize(config)
        print(f"  ✓ Main engine initialized")
        
        # Generate comprehensive report
        report = await engine.generate_comprehensive_report()
        print(f"  ✓ Report generated: {len(str(report))} characters")
        
        # Shutdown engine
        await engine.shutdown()
        print(f"  ✓ Engine shutdown complete")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False
    
    print("\n" + "=" * 50)
    print("🎉 All Phases Completed Successfully!")
    print("✅ Hotel AI Virtualization System is fully operational")
    print("\nAvailable CLI Commands:")
    print("  virtualize     - Start virtual environment")
    print("  stress-test    - Run scalability tests")
    print("  scenario       - Manage simulation scenarios")
    print("  metrics        - View performance metrics")
    print("  replay         - Replay recorded simulations")
    print("\nExample Usage:")
    print("  python3 main.py virtualize --agents 20 --guests 50 --duration 60")
    print("  python3 main.py stress-test --concurrent-users 100")
    print("  python3 main.py scenario create --name 'Test' --type peak_demand")
    print("  python3 main.py metrics dashboard")
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_virtualization_architecture())
    sys.exit(0 if success else 1)