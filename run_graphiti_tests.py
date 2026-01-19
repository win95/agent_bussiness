#!/usr/bin/env python3
"""
Graphiti Integration Test Runner
Comprehensive testing script for Hotel AI Graphiti knowledge graph system
"""
import os
import sys
import asyncio
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add the app directory to Python path
app_dir = Path(__file__).parent / "hotel-ai-app"
sys.path.insert(0, str(app_dir))
sys.path.insert(0, str(app_dir / "app"))

from app.knowledge_graph.graphiti_manager import GraphitiManager
from app.knowledge_graph.graphiti_client import GraphitiClient, GraphitiConfig
from app.knowledge_graph.graphiti_cache import GraphitiCacheManager
from app.knowledge_graph.graphiti_admin import GraphitiAdminManager
from app.core.neo4j_db import Neo4jManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('graphiti_test_results.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class GraphitiTestRunner:
    """Comprehensive test runner for Graphiti integration"""
    
    def __init__(self):
        self.test_config = GraphitiConfig(
            neo4j_uri=os.getenv("NEO4J_URI", "neo4j://localhost:7687"),
            neo4j_username=os.getenv("NEO4J_USERNAME", "neo4j"),
            neo4j_password=os.getenv("NEO4J_PASSWORD", "password"),
            redis_url=os.getenv("REDIS_URL", "redis://localhost:6379")
        )
        self.results = {
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
            "test_details": [],
            "performance_metrics": {},
            "start_time": None,
            "end_time": None
        }
    
    async def setup_test_environment(self):
        """Setup test environment with sample data"""
        logger.info("🏗️ Setting up test environment...")
        
        try:
            # Initialize connections
            self.neo4j_manager = Neo4jManager()
            await self.neo4j_manager.connect()
            logger.info("✅ Neo4j connection established")
            
            self.graphiti_client = GraphitiClient(self.test_config)
            await self.graphiti_client.initialize()
            logger.info("✅ Graphiti client initialized")
            
            self.cache_manager = GraphitiCacheManager(self.test_config)
            await self.cache_manager.initialize()
            
            self.graphiti_manager = GraphitiManager(self.test_config)
            await self.graphiti_manager.initialize()
            
            self.admin_manager = GraphitiAdminManager(self.test_config)
            await self.admin_manager.initialize()
            
            # Create sample test data
            await self.create_sample_data()
            logger.info("✅ Sample data created")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Setup failed: {e}")
            return False
    
    async def create_sample_data(self):
        """Create sample hotel data for testing"""
        logger.info("📊 Creating sample hotel data...")
        
        # Sample entities
        sample_entities = [
            {
                "name": "John Anderson",
                "type": "Person",
                "attributes": {
                    "email": "john.anderson@example.com",
                    "phone": "+1-555-0101",
                    "loyalty_tier": "Platinum",
                    "preferences": ["ocean_view", "high_floor", "late_checkout"],
                    "total_stays": 15,
                    "total_revenue": 12500
                }
            },
            {
                "name": "Maria Garcia",
                "type": "Person", 
                "attributes": {
                    "role": "Guest Services Manager",
                    "department": "Front Office",
                    "expertise": ["vip_services", "complaint_resolution", "upselling"],
                    "years_experience": 8,
                    "performance_rating": 4.8
                }
            },
            {
                "name": "Room 1205",
                "type": "Room",
                "attributes": {
                    "room_number": "1205",
                    "category": "Ocean Suite",
                    "floor": 12,
                    "amenities": ["king_bed", "balcony", "ocean_view", "mini_bar"],
                    "rate_per_night": 450,
                    "status": "available"
                }
            },
            {
                "name": "Booking BK2024031501",
                "type": "Booking",
                "attributes": {
                    "booking_id": "BK2024031501",
                    "check_in": "2024-03-15",
                    "check_out": "2024-03-18",
                    "guests": 2,
                    "room_type": "Ocean Suite",
                    "status": "confirmed",
                    "total_amount": 1350
                }
            }
        ]
        
        # Create entities
        self.entity_ids = {}
        for entity in sample_entities:
            entity_id = await self.graphiti_manager.add_entity(
                name=entity["name"],
                entity_type=entity["type"],
                attributes=entity["attributes"]
            )
            self.entity_ids[entity["name"]] = entity_id
            logger.info(f"✅ Created entity: {entity['name']}")
        
        # Create relationships
        relationships = [
            {
                "from": "John Anderson",
                "to": "Booking BK2024031501",
                "type": "MADE_BOOKING",
                "attributes": {"booking_date": "2024-02-20", "channel": "direct"}
            },
            {
                "from": "Booking BK2024031501", 
                "to": "Room 1205",
                "type": "ASSIGNED_ROOM",
                "attributes": {"assigned_date": "2024-03-14", "assigned_by": "Maria Garcia"}
            },
            {
                "from": "Maria Garcia",
                "to": "Booking BK2024031501",
                "type": "HANDLED_CHECKIN",
                "attributes": {"checkin_time": "2024-03-15 15:30"}
            },
            {
                "from": "John Anderson",
                "to": "Maria Garcia", 
                "type": "PREFERRED_CONTACT",
                "attributes": {"reason": "excellent_service", "since": "2023-06-10"}
            }
        ]
        
        for rel in relationships:
            from_id = self.entity_ids[rel["from"]]
            to_id = self.entity_ids[rel["to"]]
            
            await self.graphiti_manager.add_relationship(
                from_entity_id=from_id,
                to_entity_id=to_id,
                relationship_type=rel["type"],
                attributes=rel["attributes"]
            )
            logger.info(f"✅ Created relationship: {rel['from']} -> {rel['to']} ({rel['type']})")
    
    async def run_test(self, test_name: str, test_func, **kwargs):
        """Run a single test and track results"""
        self.results["total_tests"] += 1
        
        logger.info(f"🔍 Running test: {test_name}")
        
        try:
            start_time = datetime.utcnow()
            result = await test_func(**kwargs)
            end_time = datetime.utcnow()
            
            execution_time = (end_time - start_time).total_seconds()
            
            self.results["passed_tests"] += 1
            self.results["test_details"].append({
                "name": test_name,
                "status": "PASSED",
                "execution_time": execution_time,
                "details": result
            })
            
            logger.info(f"✅ {test_name} - PASSED ({execution_time:.3f}s)")
            
        except Exception as e:
            self.results["failed_tests"] += 1
            self.results["test_details"].append({
                "name": test_name,
                "status": "FAILED",
                "error": str(e),
                "execution_time": 0
            })
            
            logger.error(f"❌ {test_name} - FAILED: {e}")
    
    # Test methods
    async def test_neo4j_connectivity(self):
        """Test Neo4j database connectivity"""
        result = await self.neo4j_manager.execute_query("RETURN 1 as test")
        assert result[0]["test"] == 1
        return {"query_result": result}
    
    async def test_graphiti_initialization(self):
        """Test Graphiti system initialization"""
        index_status = await self.graphiti_client.check_indexes()
        assert index_status["status"] == "ready"
        return {"index_status": index_status}
    
    async def test_entity_operations(self):
        """Test entity CRUD operations"""
        # Test entity retrieval
        john_id = self.entity_ids["John Anderson"]
        entity = await self.graphiti_manager.get_entity(john_id)
        assert entity["name"] == "John Anderson"
        assert entity["type"] == "Person"
        
        return {"entity": entity}
    
    async def test_search_functionality(self):
        """Test hybrid search functionality"""
        # Test semantic search
        semantic_results = await self.graphiti_manager.hybrid_search(
            query="platinum guest ocean suite",
            search_type="semantic",
            limit=5
        )
        
        # Test keyword search
        keyword_results = await self.graphiti_manager.hybrid_search(
            query="John Anderson email",
            search_type="keyword", 
            limit=5
        )
        
        # Test hybrid search
        hybrid_results = await self.graphiti_manager.hybrid_search(
            query="luxury guest booking",
            search_type="hybrid_rrf",
            limit=10
        )
        
        return {
            "semantic_count": len(semantic_results),
            "keyword_count": len(keyword_results),
            "hybrid_count": len(hybrid_results)
        }
    
    async def test_hotel_search_configs(self):
        """Test hotel-specific search configurations"""
        # Test guest profile search
        guest_profiles = await self.graphiti_manager.search_guest_profiles(
            emails=["john.anderson@example.com"],
            limit=5
        )
        
        # Test room search
        available_rooms = await self.graphiti_manager.search_available_rooms(
            preferences=["ocean_view"],
            room_types=["Ocean Suite"],
            limit=5
        )
        
        # Test staff expertise search
        staff_expertise = await self.graphiti_manager.search_staff_expertise(
            expertise_areas=["vip_services"],
            limit=5
        )
        
        return {
            "guest_profiles": len(guest_profiles),
            "available_rooms": len(available_rooms),
            "staff_expertise": len(staff_expertise)
        }
    
    async def test_caching_performance(self):
        """Test caching system performance"""
        import time
        
        # Test memory cache
        start_time = time.time()
        await self.cache_manager.set("perf_test", {"data": "test_value"})
        cached_data = await self.cache_manager.get("perf_test")
        memory_cache_time = time.time() - start_time
        
        # Test Redis cache
        start_time = time.time()
        await self.cache_manager.set("redis_perf_test", {"data": "redis_value"}, use_redis=True)
        redis_data = await self.cache_manager.get("redis_perf_test", use_redis=True)
        redis_cache_time = time.time() - start_time
        
        # Get cache statistics
        cache_stats = await self.cache_manager.get_stats()
        
        return {
            "memory_cache_time": memory_cache_time,
            "redis_cache_time": redis_cache_time,
            "cache_stats": cache_stats
        }
    
    async def test_business_intelligence(self):
        """Test business intelligence features"""
        # Test pattern analysis
        patterns = await self.graphiti_manager.analyze_guest_patterns(
            guest_ids=[self.entity_ids["John Anderson"]],
            pattern_types=["repeat_bookings", "preferences"]
        )
        
        # Test relationship strength
        relationships = await self.graphiti_manager.get_relationship_strength(
            entity_id=self.entity_ids["John Anderson"],
            relationship_types=["MADE_BOOKING", "PREFERRED_CONTACT"]
        )
        
        return {
            "patterns": len(patterns),
            "relationships": len(relationships)
        }
    
    async def test_admin_functionality(self):
        """Test administrative functions"""
        # Health check
        health = await self.admin_manager.get_health_status()
        
        # Performance metrics
        performance = await self.admin_manager.get_performance_metrics()
        
        # Index management
        index_status = await self.admin_manager.create_missing_indexes()
        
        return {
            "health_status": health,
            "performance": performance,
            "index_status": index_status
        }
    
    async def test_error_handling(self):
        """Test error handling mechanisms"""
        # Test invalid entity creation
        try:
            await self.graphiti_manager.add_entity(
                name="",  # Empty name
                entity_type="Person",
                attributes={}
            )
            assert False, "Should have raised ValueError"
        except ValueError:
            pass  # Expected
        
        # Test invalid search
        try:
            await self.graphiti_manager.hybrid_search(
                query="",  # Empty query
                search_type="invalid_type"
            )
            assert False, "Should have raised ValueError"
        except ValueError:
            pass  # Expected
        
        return {"error_handling": "working"}
    
    async def run_all_tests(self):
        """Execute all tests"""
        logger.info("🚀 Starting Graphiti Integration Test Suite")
        self.results["start_time"] = datetime.utcnow().isoformat()
        
        # Setup test environment
        if not await self.setup_test_environment():
            logger.error("❌ Test environment setup failed")
            return False
        
        # Define tests to run
        tests = [
            ("Neo4j Connectivity", self.test_neo4j_connectivity),
            ("Graphiti Initialization", self.test_graphiti_initialization),
            ("Entity Operations", self.test_entity_operations),
            ("Search Functionality", self.test_search_functionality),
            ("Hotel Search Configs", self.test_hotel_search_configs),
            ("Caching Performance", self.test_caching_performance),
            ("Business Intelligence", self.test_business_intelligence),
            ("Admin Functionality", self.test_admin_functionality),
            ("Error Handling", self.test_error_handling)
        ]
        
        # Run all tests
        for test_name, test_func in tests:
            await self.run_test(test_name, test_func)
        
        self.results["end_time"] = datetime.utcnow().isoformat()
        await self.generate_report()
        
        return self.results["failed_tests"] == 0
    
    async def generate_report(self):
        """Generate comprehensive test report"""
        logger.info("📊 Generating test report...")
        
        # Calculate performance metrics
        total_time = sum(test["execution_time"] for test in self.results["test_details"])
        avg_time = total_time / self.results["total_tests"] if self.results["total_tests"] > 0 else 0
        
        self.results["performance_metrics"] = {
            "total_execution_time": total_time,
            "average_test_time": avg_time,
            "fastest_test": min(self.results["test_details"], key=lambda x: x["execution_time"])["name"] if self.results["test_details"] else None,
            "slowest_test": max(self.results["test_details"], key=lambda x: x["execution_time"])["name"] if self.results["test_details"] else None
        }
        
        # Save report to file
        report_file = f"graphiti_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        
        # Print summary
        print("\n" + "="*80)
        print("🏨 GRAPHITI INTEGRATION TEST REPORT")
        print("="*80)
        print(f"📊 Total Tests: {self.results['total_tests']}")
        print(f"✅ Passed: {self.results['passed_tests']}")
        print(f"❌ Failed: {self.results['failed_tests']}")
        print(f"📈 Success Rate: {(self.results['passed_tests']/self.results['total_tests']*100):.1f}%")
        print(f"⏱️ Total Execution Time: {total_time:.3f}s")
        print(f"📄 Detailed Report: {report_file}")
        
        if self.results["failed_tests"] > 0:
            print("\n❌ Failed Tests:")
            for test in self.results["test_details"]:
                if test["status"] == "FAILED":
                    print(f"  • {test['name']}: {test.get('error', 'Unknown error')}")
        
        print("="*80)


async def main():
    """Main test runner entry point"""
    runner = GraphitiTestRunner()
    success = await runner.run_all_tests()
    
    if success:
        logger.info("🎉 All tests passed! Graphiti integration is working correctly.")
        sys.exit(0)
    else:
        logger.error("❌ Some tests failed. Please check the detailed report.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())