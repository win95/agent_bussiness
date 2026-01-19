"""
Scalability Testing Framework for Hotel AI Virtualization
Comprehensive load generation and performance testing system
"""

import asyncio
import time
import random
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict, deque
import concurrent.futures
try:
    import psutil
except ImportError:
    psutil = None
import json

from .virtual_data_architecture import VirtualizationConfig, VirtualizationScale
from .multi_agent_coordination import CoordinationManager, CoordinationTask
from .guest_interaction_system import GuestInteractionSimulator, VirtualGuest, GuestProfileType

logger = logging.getLogger(__name__)

class TestType(Enum):
    """Types of scalability tests"""
    CONCURRENT_USERS = "concurrent_users"
    AGENT_COORDINATION = "agent_coordination"
    DATABASE_STRESS = "database_stress"
    API_ENDPOINTS = "api_endpoints"
    WEBSOCKET_CONNECTIONS = "websocket_connections"
    PEAK_DEMAND = "peak_demand"
    SUSTAINED_LOAD = "sustained_load"
    BURST_TRAFFIC = "burst_traffic"

class LoadPattern(Enum):
    """Load generation patterns"""
    CONSTANT = "constant"
    GRADUAL_RAMP = "gradual_ramp"
    SPIKE = "spike"
    WAVE = "wave"
    RANDOM = "random"

@dataclass
class LoadTestConfig:
    """Configuration for load testing"""
    test_type: TestType
    duration: timedelta
    target_load: int  # Target concurrent users/operations
    ramp_up_time: timedelta = field(default_factory=lambda: timedelta(minutes=5))
    ramp_down_time: timedelta = field(default_factory=lambda: timedelta(minutes=2))
    load_pattern: LoadPattern = LoadPattern.CONSTANT
    test_scenarios: List[str] = field(default_factory=list)
    resource_limits: Dict[str, float] = field(default_factory=dict)
    
@dataclass
class PerformanceMetric:
    """Performance metric data point"""
    metric_name: str
    value: float
    unit: str = ""
    tags: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class TestResult:
    """Results from a scalability test"""
    test_id: str
    test_type: TestType
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    duration: Optional[timedelta] = None
    success: bool = False
    error_message: Optional[str] = None
    metrics: List[PerformanceMetric] = field(default_factory=list)
    resource_usage: Dict[str, List[float]] = field(default_factory=lambda: defaultdict(list))
    bottlenecks: List[Dict[str, Any]] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

class ResourceMonitor:
    """Monitor system resources during testing"""
    
    def __init__(self):
        self.monitoring = False
        self.monitoring_task = None
        self.metrics_history = defaultdict(list)
        
    async def start_monitoring(self, interval: float = 1.0):
        """Start resource monitoring"""
        self.monitoring = True
        self.monitoring_task = asyncio.create_task(self._monitor_loop(interval))
    
    async def stop_monitoring(self):
        """Stop resource monitoring"""
        self.monitoring = False
        if self.monitoring_task:
            await self.monitoring_task
    
    async def _monitor_loop(self, interval: float):
        """Main monitoring loop"""
        while self.monitoring:
            timestamp = datetime.now()
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=None)
            self.metrics_history["cpu_percent"].append({
                "timestamp": timestamp,
                "value": cpu_percent
            })
            
            # Memory usage
            memory = psutil.virtual_memory()
            self.metrics_history["memory_percent"].append({
                "timestamp": timestamp,
                "value": memory.percent
            })
            
            # Disk usage
            disk = psutil.disk_usage('/')
            self.metrics_history["disk_percent"].append({
                "timestamp": timestamp,
                "value": (disk.used / disk.total) * 100
            })
            
            # Network I/O
            network = psutil.net_io_counters()
            self.metrics_history["network_bytes_sent"].append({
                "timestamp": timestamp,
                "value": network.bytes_sent
            })
            self.metrics_history["network_bytes_recv"].append({
                "timestamp": timestamp,
                "value": network.bytes_recv
            })
            
            await asyncio.sleep(interval)
    
    def get_current_metrics(self) -> Dict[str, float]:
        """Get current resource metrics"""
        return {
            "cpu_percent": psutil.cpu_percent(interval=None),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": (psutil.disk_usage('/').used / psutil.disk_usage('/').total) * 100
        }

class LoadGenerator:
    """Generate load for scalability testing"""
    
    def __init__(self, config: VirtualizationConfig):
        self.config = config
        self.active_generators = []
        self.generated_load = 0
    
    async def generate_concurrent_users(self, config: LoadTestConfig) -> List[VirtualGuest]:
        """Generate concurrent virtual users"""
        guests = []
        
        # Generate guests based on target load
        for i in range(config.target_load):
            profile_type = random.choice(list(GuestProfileType))
            
            guest = VirtualGuest(
                id=f"load_test_user_{i}",
                name=f"Load Test User {i}",
                profile_type=profile_type,
                satisfaction_level=random.uniform(0.6, 0.9),
                loyalty_level=random.choice(["bronze", "silver", "gold", "platinum"]),
                spending_level=random.uniform(0.8, 1.5),
                communication_preference=random.choice(["digital", "personal", "mixed"])
            )
            
            guests.append(guest)
        
        logger.info(f"Generated {len(guests)} concurrent virtual users")
        return guests
    
    async def generate_agent_load(self, agent_count: int, task_rate: float) -> List[CoordinationTask]:
        """Generate load for agent coordination system"""
        tasks = []
        
        # Generate tasks at specified rate
        for i in range(int(task_rate * 60)):  # tasks per minute
            task = CoordinationTask(
                id=f"load_task_{i}",
                type=random.choice(["guest_request", "maintenance", "housekeeping", "service"]),
                priority=random.randint(1, 5),
                department=random.choice(["front_office", "housekeeping", "food_beverage", "maintenance"]),
                estimated_duration=timedelta(minutes=random.randint(15, 120)),
                coordination_requirements=random.choice([[], ["front_office"], ["housekeeping", "maintenance"]])
            )
            tasks.append(task)
        
        logger.info(f"Generated {len(tasks)} tasks for agent load testing")
        return tasks
    
    async def apply_load_pattern(self, config: LoadTestConfig, 
                                generator_func: Callable) -> List[Any]:
        """Apply specific load pattern to generated load"""
        generated_items = []
        
        if config.load_pattern == LoadPattern.CONSTANT:
            # Generate all at once
            generated_items = await generator_func(config.target_load)
            
        elif config.load_pattern == LoadPattern.GRADUAL_RAMP:
            # Gradually ramp up load
            ramp_steps = int(config.ramp_up_time.total_seconds() / 60)  # steps per minute
            step_size = config.target_load / ramp_steps
            
            for step in range(ramp_steps):
                step_load = int(step_size * (step + 1))
                step_items = await generator_func(step_load)
                generated_items.extend(step_items)
                await asyncio.sleep(60)  # Wait 1 minute between steps
                
        elif config.load_pattern == LoadPattern.SPIKE:
            # Generate spike pattern
            base_load = int(config.target_load * 0.3)
            spike_load = config.target_load
            
            # Base load
            base_items = await generator_func(base_load)
            generated_items.extend(base_items)
            
            # Spike load
            spike_items = await generator_func(spike_load - base_load)
            generated_items.extend(spike_items)
            
        elif config.load_pattern == LoadPattern.WAVE:
            # Generate wave pattern
            wave_cycles = 3
            for cycle in range(wave_cycles):
                peak_load = int(config.target_load * (0.5 + 0.5 * (cycle + 1) / wave_cycles))
                cycle_items = await generator_func(peak_load)
                generated_items.extend(cycle_items)
                await asyncio.sleep(config.duration.total_seconds() / wave_cycles)
        
        return generated_items

class ScalabilityTestFramework:
    """Main scalability testing framework"""
    
    def __init__(self, config: VirtualizationConfig):
        self.config = config
        self.coordination_manager = None
        self.guest_simulator = None
        self.resource_monitor = ResourceMonitor()
        self.load_generator = LoadGenerator(config)
        self.test_results: List[TestResult] = []
        
        # Performance tracking
        self.performance_metrics = defaultdict(list)
        self.response_times = defaultdict(list)
        self.throughput_data = defaultdict(list)
        
    async def initialize(self):
        """Initialize testing framework components"""
        self.coordination_manager = CoordinationManager(self.config)
        self.guest_simulator = GuestInteractionSimulator(self.config)
        
        await self.resource_monitor.start_monitoring()
        logger.info("Scalability test framework initialized")
    
    async def run_scalability_test(self, test_config: LoadTestConfig) -> TestResult:
        """Run a complete scalability test"""
        test_id = f"test_{test_config.test_type.value}_{int(time.time())}"
        logger.info(f"Starting scalability test {test_id}")
        
        result = TestResult(
            test_id=test_id,
            test_type=test_config.test_type
        )
        
        try:
            # Start resource monitoring
            await self.resource_monitor.start_monitoring()
            
            # Run test based on type
            if test_config.test_type == TestType.CONCURRENT_USERS:
                await self._run_concurrent_users_test(test_config, result)
            elif test_config.test_type == TestType.AGENT_COORDINATION:
                await self._run_agent_coordination_test(test_config, result)
            elif test_config.test_type == TestType.DATABASE_STRESS:
                await self._run_database_stress_test(test_config, result)
            elif test_config.test_type == TestType.PEAK_DEMAND:
                await self._run_peak_demand_test(test_config, result)
            elif test_config.test_type == TestType.SUSTAINED_LOAD:
                await self._run_sustained_load_test(test_config, result)
            else:
                raise ValueError(f"Unsupported test type: {test_config.test_type}")
            
            result.success = True
            result.end_time = datetime.now()
            result.duration = result.end_time - result.start_time
            
            # Generate summary
            result.summary = await self._generate_test_summary(result)
            
            logger.info(f"Scalability test {test_id} completed successfully")
            
        except Exception as e:
            result.success = False
            result.error_message = str(e)
            result.end_time = datetime.now()
            result.duration = result.end_time - result.start_time
            
            logger.error(f"Scalability test {test_id} failed: {e}")
        
        finally:
            await self.resource_monitor.stop_monitoring()
            result.resource_usage = self.resource_monitor.metrics_history
            self.test_results.append(result)
        
        return result
    
    async def _run_concurrent_users_test(self, config: LoadTestConfig, result: TestResult):
        """Run concurrent users load test"""
        logger.info(f"Running concurrent users test with {config.target_load} users")
        
        # Generate virtual users
        guests = await self.load_generator.generate_concurrent_users(config)
        
        # Register all guests
        for guest in guests:
            await self.guest_simulator.register_guest(guest)
        
        # Simulate concurrent interactions
        start_time = time.time()
        tasks = []
        
        for guest in guests:
            task = asyncio.create_task(self._simulate_user_interactions(guest, config.duration))
            tasks.append(task)
        
        # Wait for all tasks to complete
        await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # Record metrics
        result.metrics.append(PerformanceMetric(
            metric_name="total_interactions",
            value=len(self.guest_simulator.interaction_history),
            unit="count"
        ))
        
        result.metrics.append(PerformanceMetric(
            metric_name="interactions_per_second",
            value=len(self.guest_simulator.interaction_history) / total_time,
            unit="ips"
        ))
        
        result.metrics.append(PerformanceMetric(
            metric_name="average_response_time",
            value=statistics.mean([rt for rt in self.response_times["user_interaction"]]) if self.response_times["user_interaction"] else 0,
            unit="seconds"
        ))
    
    async def _run_agent_coordination_test(self, config: LoadTestConfig, result: TestResult):
        """Run agent coordination load test"""
        logger.info(f"Running agent coordination test with {config.target_load} tasks")
        
        # Create virtual agents for testing
        from .virtual_data_architecture import VirtualAgent, AgentDepartment
        
        departments = list(AgentDepartment)
        agent_count = min(20, config.target_load // 5)  # Scale agents with load
        
        for i in range(agent_count):
            agent = VirtualAgent(
                id=f"test_agent_{i}",
                name=f"Test Agent {i}",
                department=random.choice(departments),
                skill_level=random.uniform(0.6, 0.95),
                efficiency=random.uniform(0.7, 0.9),
                coordination_score=random.uniform(0.7, 0.9)
            )
            await self.coordination_manager.register_agent(agent)
        
        # Generate coordination tasks
        tasks = await self.load_generator.generate_agent_load(
            agent_count, config.target_load / (config.duration.total_seconds() / 60)
        )
        
        # Execute tasks
        start_time = time.time()
        completed_tasks = 0
        
        for task in tasks:
            success = await self.coordination_manager.assign_task(task.id)
            if success:
                # Simulate task completion
                await asyncio.sleep(random.uniform(0.1, 2.0))
                await self.coordination_manager.complete_task(task.id)
                completed_tasks += 1
        
        total_time = time.time() - start_time
        
        # Record metrics
        result.metrics.append(PerformanceMetric(
            metric_name="tasks_completed",
            value=completed_tasks,
            unit="count"
        ))
        
        result.metrics.append(PerformanceMetric(
            metric_name="tasks_per_second",
            value=completed_tasks / total_time,
            unit="tps"
        ))
        
        # Get coordination efficiency
        coord_metrics = await self.coordination_manager.get_coordination_metrics()
        result.metrics.append(PerformanceMetric(
            metric_name="coordination_efficiency",
            value=coord_metrics.get("coordination_efficiency", 0),
            unit="percentage"
        ))
    
    async def _run_database_stress_test(self, config: LoadTestConfig, result: TestResult):
        """Run database stress test"""
        logger.info(f"Running database stress test with {config.target_load} operations")
        
        # Simulate database operations
        operations = ["read", "write", "update", "delete", "query"]
        operation_times = []
        
        start_time = time.time()
        
        for i in range(config.target_load):
            operation = random.choice(operations)
            
            # Simulate operation latency
            operation_start = time.time()
            
            if operation == "read":
                await self._simulate_read_operation()
            elif operation == "write":
                await self._simulate_write_operation()
            elif operation == "update":
                await self._simulate_update_operation()
            elif operation == "delete":
                await self._simulate_delete_operation()
            elif operation == "query":
                await self._simulate_query_operation()
            
            operation_time = time.time() - operation_start
            operation_times.append(operation_time)
        
        total_time = time.time() - start_time
        
        # Record metrics
        result.metrics.append(PerformanceMetric(
            metric_name="database_operations",
            value=config.target_load,
            unit="count"
        ))
        
        result.metrics.append(PerformanceMetric(
            metric_name="operations_per_second",
            value=config.target_load / total_time,
            unit="ops"
        ))
        
        result.metrics.append(PerformanceMetric(
            metric_name="average_operation_time",
            value=statistics.mean(operation_times),
            unit="seconds"
        ))
        
        result.metrics.append(PerformanceMetric(
            metric_name="p95_operation_time",
            value=statistics.quantiles(operation_times, n=20)[18] if len(operation_times) > 20 else max(operation_times),
            unit="seconds"
        ))
    
    async def _run_peak_demand_test(self, config: LoadTestConfig, result: TestResult):
        """Run peak demand simulation test"""
        logger.info("Running peak demand simulation")
        
        # Simulate peak demand scenario (check-in rush, checkout rush, etc.)
        peak_scenarios = ["checkin_rush", "dinner_rush", "emergency_situation"]
        
        for scenario in peak_scenarios:
            await self._simulate_peak_scenario(scenario, result)
    
    async def _run_sustained_load_test(self, config: LoadTestConfig, result: TestResult):
        """Run sustained load test"""
        logger.info(f"Running sustained load test for {config.duration}")
        
        # Generate sustained load over the duration
        checkpoints = []
        elapsed = 0
        
        while elapsed < config.duration.total_seconds():
            checkpoint_time = time.time()
            
            # Generate load at current time
            current_load = await self.load_generator.generate_concurrent_users(
                LoadTestConfig(
                    test_type=TestType.CONCURRENT_USERS,
                    duration=timedelta(minutes=5),
                    target_load=config.target_load,
                    load_pattern=LoadPattern.CONSTANT
                )
            )
            
            # Measure performance at checkpoint
            checkpoint_duration = time.time() - checkpoint_time
            checkpoints.append({
                "elapsed_seconds": elapsed,
                "load_size": len(current_load),
                "checkpoint_duration": checkpoint_duration,
                "performance_score": await self._calculate_performance_score()
            })
            
            elapsed += checkpoint_duration
            
            # Check resource limits
            current_resources = self.resource_monitor.get_current_metrics()
            for resource, limit in config.resource_limits.items():
                if current_resources.get(resource, 0) > limit:
                    result.bottlenecks.append({
                        "resource": resource,
                        "current_value": current_resources[resource],
                        "limit": limit,
                        "timestamp": datetime.now()
                    })
        
        result.metrics.append(PerformanceMetric(
            metric_name="sustained_load_checkpoints",
            value=len(checkpoints),
            unit="count"
        ))
        
        result.summary["checkpoints"] = checkpoints
    
    async def _simulate_user_interactions(self, guest: VirtualGuest, duration: timedelta):
        """Simulate individual user interactions"""
        end_time = datetime.now() + duration
        
        while datetime.now() < end_time:
            # Random interaction
            interaction_types = ["booking_inquiry", "service_request", "complaint", "compliment"]
            interaction_type = random.choice(interaction_types)
            
            start_time = time.time()
            
            if interaction_type == "booking_inquiry":
                await self.guest_simulator.simulate_booking_journey(guest.id)
            else:
                # Simulate service interaction
                request = await self.guest_simulator._simulate_service_request(guest, {})
                await self.guest_simulator.process_service_request(
                    request.id,
                    {"quality": random.uniform(0.7, 1.0)}
                )
            
            response_time = time.time() - start_time
            self.response_times["user_interaction"].append(response_time)
            
            # Random delay between interactions
            await asyncio.sleep(random.uniform(1, 10))
    
    async def _simulate_peak_scenario(self, scenario: str, result: TestResult):
        """Simulate specific peak demand scenario"""
        if scenario == "checkin_rush":
            # Simulate 50 guests checking in simultaneously
            guests = []
            for i in range(50):
                guest = VirtualGuest(
                    id=f"peak_guest_{i}",
                    name=f"Peak Guest {i}",
                    profile_type=random.choice(list(GuestProfileType)),
                    satisfaction_level=random.uniform(0.7, 0.9),
                    loyalty_level=random.choice(["silver", "gold"]),
                    spending_level=random.uniform(0.9, 1.3),
                    communication_preference="digital"
                )
                guests.append(guest)
                await self.guest_simulator.register_guest(guest)
            
            start_time = time.time()
            
            # Process all check-ins concurrently
            tasks = []
            for guest in guests:
                task = asyncio.create_task(
                    self.guest_simulator.simulate_booking_journey(guest.id, timedelta(minutes=30))
                )
                tasks.append(task)
            
            await asyncio.gather(*tasks, return_exceptions=True)
            
            total_time = time.time() - start_time
            
            result.metrics.append(PerformanceMetric(
                metric_name=f"checkin_rush_time",
                value=total_time,
                unit="seconds"
            ))
    
    async def _simulate_read_operation(self):
        """Simulate database read operation"""
        await asyncio.sleep(random.uniform(0.001, 0.01))  # 1-10ms read time
    
    async def _simulate_write_operation(self):
        """Simulate database write operation"""
        await asyncio.sleep(random.uniform(0.005, 0.02))  # 5-20ms write time
    
    async def _simulate_update_operation(self):
        """Simulate database update operation"""
        await asyncio.sleep(random.uniform(0.003, 0.015))  # 3-15ms update time
    
    async def _simulate_delete_operation(self):
        """Simulate database delete operation"""
        await asyncio.sleep(random.uniform(0.002, 0.01))  # 2-10ms delete time
    
    async def _simulate_query_operation(self):
        """Simulate database query operation"""
        # Queries can be more expensive
        await asyncio.sleep(random.uniform(0.01, 0.1))  # 10-100ms query time
    
    async def _calculate_performance_score(self) -> float:
        """Calculate current performance score (0-1)"""
        # Base score from resource usage
        resources = self.resource_monitor.get_current_metrics()
        
        cpu_score = max(0, 1 - (resources["cpu_percent"] / 100))
        memory_score = max(0, 1 - (resources["memory_percent"] / 100))
        
        # Response time score
        if self.response_times["user_interaction"]:
            avg_response_time = statistics.mean(self.response_times["user_interaction"])
            response_score = max(0, 1 - (avg_response_time / 2.0))  # 2 seconds as baseline
        else:
            response_score = 1.0
        
        return (cpu_score + memory_score + response_score) / 3.0
    
    async def _generate_test_summary(self, result: TestResult) -> Dict[str, Any]:
        """Generate comprehensive test summary"""
        summary = {
            "test_id": result.test_id,
            "test_type": result.test_type.value,
            "success": result.success,
            "duration_seconds": result.duration.total_seconds() if result.duration else 0,
            "total_metrics": len(result.metrics),
            "bottlenecks_detected": len(result.bottlenecks),
            "resource_usage": {}
        }
        
        # Calculate resource usage averages
        for resource, data in result.resource_usage.items():
            if data:
                values = [item["value"] for item in data]
                summary["resource_usage"][resource] = {
                    "average": statistics.mean(values),
                    "min": min(values),
                    "max": max(values),
                    "std_dev": statistics.stdev(values) if len(values) > 1 else 0
                }
        
        # Performance metrics summary
        summary["performance_metrics"] = {}
        for metric in result.metrics:
            summary["performance_metrics"][metric.metric_name] = {
                "value": metric.value,
                "unit": metric.unit
            }
        
        # Overall performance score
        summary["overall_performance_score"] = await self._calculate_overall_score(result)
        
        return summary
    
    async def _calculate_overall_score(self, result: TestResult) -> float:
        """Calculate overall test performance score"""
        if not result.metrics:
            return 0.0
        
        # Score based on metrics (higher is better for most, lower is better for response times)
        scores = []
        
        for metric in result.metrics:
            if "response_time" in metric.metric_name or "operation_time" in metric.metric_name:
                # Lower is better - normalize assuming 2 seconds as poor performance
                score = max(0, 1 - (metric.value / 2.0))
            elif "efficiency" in metric.metric_name:
                # Already normalized (0-1)
                score = metric.value
            elif metric.unit == "ips" or metric.unit == "ops" or metric.unit == "tps":
                # Higher is better - normalize assuming 100 as good performance
                score = min(1.0, metric.value / 100.0)
            else:
                # Generic scoring
                score = 0.8  # Default decent score
            
            scores.append(score)
        
        return statistics.mean(scores) if scores else 0.0
    
    async def generate_comprehensive_report(self) -> Dict[str, Any]:
        """Generate comprehensive scalability testing report"""
        report = {
            "generated_at": datetime.now().isoformat(),
            "total_tests": len(self.test_results),
            "successful_tests": len([t for t in self.test_results if t.success]),
            "failed_tests": len([t for t in self.test_results if not t.success]),
            "test_types": {},
            "performance_trends": {},
            "bottleneck_analysis": {},
            "recommendations": []
        }
        
        # Group tests by type
        by_type = defaultdict(list)
        for test in self.test_results:
            by_type[test.test_type.value].append(test)
        
        for test_type, tests in by_type.items():
            report["test_types"][test_type] = {
                "count": len(tests),
                "success_rate": len([t for t in tests if t.success]) / len(tests),
                "average_duration": statistics.mean([t.duration.total_seconds() for t in tests if t.duration]),
                "average_performance_score": statistics.mean([t.summary.get("overall_performance_score", 0) for t in tests])
            }
        
        # Bottleneck analysis
        all_bottlenecks = []
        for test in self.test_results:
            all_bottlenecks.extend(test.bottlenecks)
        
        bottleneck_counts = defaultdict(int)
        for bottleneck in all_bottlenecks:
            bottleneck_counts[bottleneck["resource"]] += 1
        
        report["bottleneck_analysis"] = dict(bottleneck_counts)
        
        # Generate recommendations
        report["recommendations"] = self._generate_recommendations(report)
        
        return report
    
    def _generate_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate performance recommendations based on test results"""
        recommendations = []
        
        # Check for common bottlenecks
        if "cpu_percent" in report["bottleneck_analysis"] and report["bottleneck_analysis"]["cpu_percent"] > 3:
            recommendations.append("Consider scaling CPU resources or optimizing computation-heavy operations")
        
        if "memory_percent" in report["bottleneck_analysis"] and report["bottleneck_analysis"]["memory_percent"] > 3:
            recommendations.append("Memory usage frequently hits limits - consider memory optimization or scaling")
        
        # Check test-specific performance
        for test_type, data in report["test_types"].items():
            if data["average_performance_score"] < 0.7:
                if test_type == "concurrent_users":
                    recommendations.append("User concurrency performance needs improvement - optimize user interaction handling")
                elif test_type == "agent_coordination":
                    recommendations.append("Agent coordination efficiency is low - review coordination algorithms")
                elif test_type == "database_stress":
                    recommendations.append("Database performance under stress is poor - consider query optimization or scaling")
        
        # Success rate recommendations
        if report["successful_tests"] / report["total_tests"] < 0.9:
            recommendations.append("Test success rate is below 90% - investigate test stability and system reliability")
        
        if not recommendations:
            recommendations.append("System performance is excellent - current architecture scales well under tested conditions")
        
        return recommendations

if __name__ == "__main__":
    # Example usage
    async def test_scalability():
        config = VirtualizationConfig(scale=VirtualizationScale.MEDIUM)
        framework = ScalabilityTestFramework(config)
        await framework.initialize()
        
        # Run concurrent users test
        test_config = LoadTestConfig(
            test_type=TestType.CONCURRENT_USERS,
            duration=timedelta(minutes=5),
            target_load=100,
            ramp_up_time=timedelta(minutes=1),
            load_pattern=LoadPattern.GRADUAL_RAMP
        )
        
        result = await framework.run_scalability_test(test_config)
        print(f"Test completed: {result.success}")
        print(f"Summary: {result.summary}")
        
        # Generate comprehensive report
        report = await framework.generate_comprehensive_report()
        print(f"Report: {json.dumps(report, indent=2, default=str)}")
    
    asyncio.run(test_scalability())