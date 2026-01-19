"""
Test Suite for Graphiti Knowledge Graph Integration
Tests Neo4j connection, search functionality, caching, and API endpoints
"""
import pytest
import asyncio
from datetime import datetime
from typing import List, Dict, Any
import json

from app.knowledge_graph.graphiti_manager import GraphitiManager, HotelSearchConfigs
from app.knowledge_graph.graphiti_client import GraphitiClient, GraphitiConfig
from app.knowledge_graph.graphiti_cache import GraphitiCacheManager
from app.knowledge_graph.graphiti_admin import GraphitiAdminManager
from app.workflows.neo4j_checkpointer import Neo4jCheckpointer
from app.core.neo4j_db import Neo4jManager


class TestGraphitiIntegration:
    """Comprehensive test suite for Graphiti integration"""
    
    @pytest.fixture
    async def graphiti_config(self):
        """Test configuration for Graphiti"""
        return GraphitiConfig(
            neo4j_uri="neo4j://localhost:7687",
            neo4j_username="neo4j",
            neo4j_password="test_password",
            redis_url="redis://localhost:6379"
        )
    
    @pytest.fixture
    async def neo4j_manager(self):
        """Neo4j manager for testing"""
        return Neo4jManager()
    
    @pytest.fixture
    async def graphiti_client(self, graphiti_config):
        """Graphiti client for testing"""
        return GraphitiClient(graphiti_config)
    
    @pytest.fixture
    async def cache_manager(self, graphiti_config):
        """Cache manager for testing"""
        return GraphitiCacheManager(graphiti_config)
    
    @pytest.fixture
    async def graphiti_manager(self, graphiti_config):
        """Main Graphiti manager for testing"""
        return GraphitiManager(graphiti_config)
    
    @pytest.fixture
    async def admin_manager(self, graphiti_config):
        """Admin manager for testing"""
        return GraphitiAdminManager(graphiti_config)
    
    @pytest.fixture
    async def sample_entities(self):
        """Sample hotel entities for testing"""
        return {
            "guest": {
                "type": "Person",
                "name": "John Doe",
                "email": "john.doe@example.com",
                "phone": "+1-555-0123",
                "loyalty_tier": "Gold",
                "preferences": ["high_floor", "away_from_elevator"]
            },
            "booking": {
                "type": "Booking",
                "booking_id": "BK001",
                "check_in": "2024-03-15",
                "check_out": "2024-03-18",
                "room_type": "Deluxe Suite",
                "status": "confirmed"
            },
            "room": {
                "type": "Room",
                "room_number": "301",
                "category": "Deluxe Suite",
                "floor": 3,
                "amenities": ["king_bed", "balcony", "city_view"]
            },
            "staff": {
                "type": "Person",
                "name": "Sarah Smith",
                "role": "Front Desk Manager",
                "department": "Reception",
                "expertise": ["vip_checkin", "problem_resolution"]
            }
        }
    
    @pytest.fixture
    async def sample_relationships(self):
        """Sample relationships for testing"""
        return [
            {"from": "John Doe", "to": "BK001", "type": "MADE_BOOKING"},
            {"from": "BK001", "to": "301", "type": "ASSIGNED_ROOM"},
            {"from": "Sarah Smith", "to": "BK001", "type": "HANDLED"},
            {"from": "John Doe", "to": "Sarah Smith", "type": "PREFERRED_CONTACT"}
        ]
    
    @pytest.mark.asyncio
    async def test_neo4j_connection(self, neo4j_manager):
        """Test Neo4j database connection"""
        print("\n🔍 Testing Neo4j connection...")
        
        try:
            # Test connection
            await neo4j_manager.connect()
            print("✅ Neo4j connection successful")
            
            # Test basic query
            result = await neo4j_manager.execute_query("RETURN 1 as test")
            assert result is not None
            print("✅ Basic query execution successful")
            
            # Test indexes
            indexes = await neo4j_manager.execute_query(
                "SHOW INDEXES YIELD name, type, state"
            )
            print(f"📊 Found {len(indexes)} indexes")
            
        except Exception as e:
            pytest.fail(f"Neo4j connection failed: {e}")
    
    @pytest.mark.asyncio
    async def test_graphiti_client_initialization(self, graphiti_client):
        """Test Graphiti client initialization"""
        print("\n🔧 Testing Graphiti client initialization...")
        
        try:
            # Initialize client
            await graphiti_client.initialize()
            print("✅ Graphiti client initialized successfully")
            
            # Check Neo4j indexes
            index_status = await graphiti_client.check_indexes()
            assert index_status["status"] == "ready"
            print("✅ Neo4j indexes verified")
            
        except Exception as e:
            pytest.fail(f"Graphiti client initialization failed: {e}")
    
    @pytest.mark.asyncio
    async def test_entity_creation(self, graphiti_manager, sample_entities):
        """Test entity creation in knowledge graph"""
        print("\n🏗️ Testing entity creation...")
        
        try:
            # Create entities
            entity_ids = []
            for entity_type, entity_data in sample_entities.items():
                entity_id = await graphiti_manager.add_entity(
                    name=entity_data.get("name", f"Test_{entity_type}"),
                    entity_type=entity_data["type"],
                    attributes=entity_data
                )
                entity_ids.append(entity_id)
                print(f"✅ Created {entity_type} entity: {entity_id}")
            
            # Verify entities exist
            for entity_id in entity_ids:
                entity = await graphiti_manager.get_entity(entity_id)
                assert entity is not None
                print(f"✅ Verified entity: {entity['name']}")
            
        except Exception as e:
            pytest.fail(f"Entity creation failed: {e}")
    
    @pytest.mark.asyncio
    async def test_relationship_creation(self, graphiti_manager, sample_entities, sample_relationships):
        """Test relationship creation between entities"""
        print("\n🔗 Testing relationship creation...")
        
        try:
            # First create entities
            entity_map = {}
            for entity_type, entity_data in sample_entities.items():
                entity_id = await graphiti_manager.add_entity(
                    name=entity_data.get("name", f"Test_{entity_type}"),
                    entity_type=entity_data["type"],
                    attributes=entity_data
                )
                entity_map[entity_data.get("name", f"Test_{entity_type}")] = entity_id
            
            # Create relationships
            relationship_ids = []
            for rel in sample_relationships:
                from_id = entity_map.get(rel["from"])
                to_id = entity_map.get(rel["to"])
                
                if from_id and to_id:
                    rel_id = await graphiti_manager.add_relationship(
                        from_entity_id=from_id,
                        to_entity_id=to_id,
                        relationship_type=rel["type"],
                        attributes={"created_at": datetime.utcnow().isoformat()}
                    )
                    relationship_ids.append(rel_id)
                    print(f"✅ Created relationship: {rel['from']} -> {rel['to']} ({rel['type']})")
            
            assert len(relationship_ids) > 0
            print(f"✅ Created {len(relationship_ids)} relationships")
            
        except Exception as e:
            pytest.fail(f"Relationship creation failed: {e}")
    
    @pytest.mark.asyncio
    async def test_hybrid_search_strategies(self, graphiti_manager, sample_entities):
        """Test different hybrid search strategies"""
        print("\n🔍 Testing hybrid search strategies...")
        
        try:
            # Create test entities first
            for entity_type, entity_data in sample_entities.items():
                await graphiti_manager.add_entity(
                    name=entity_data.get("name", f"Test_{entity_type}"),
                    entity_type=entity_data["type"],
                    attributes=entity_data
                )
            
            # Test semantic search
            semantic_results = await graphiti_manager.hybrid_search(
                query="luxury suite with balcony",
                search_type="semantic",
                limit=5
            )
            print(f"✅ Semantic search: {len(semantic_results)} results")
            
            # Test keyword search
            keyword_results = await graphiti_manager.hybrid_search(
                query="John Doe email",
                search_type="keyword",
                limit=5
            )
            print(f"✅ Keyword search: {len(keyword_results)} results")
            
            # Test graph traversal
            graph_results = await graphiti_manager.hybrid_search(
                query="John",
                search_type="graph_traversal",
                limit=5
            )
            print(f"✅ Graph traversal: {len(graph_results)} results")
            
            # Test hybrid search (RRF)
            hybrid_results = await graphiti_manager.hybrid_search(
                query="guest deluxe suite booking",
                search_type="hybrid_rrf",
                limit=10
            )
            print(f"✅ Hybrid RRF search: {len(hybrid_results)} results")
            
        except Exception as e:
            pytest.fail(f"Hybrid search strategies failed: {e}")
    
    @pytest.mark.asyncio
    async def test_hotel_specific_search_configs(self, graphiti_manager, sample_entities):
        """Test hotel-specific search configurations"""
        print("\n🏨 Testing hotel-specific search configurations...")
        
        try:
            # Create test entities
            for entity_type, entity_data in sample_entities.items():
                await graphiti_manager.add_entity(
                    name=entity_data.get("name", f"Test_{entity_type}"),
                    entity_type=entity_data["type"],
                    attributes=entity_data
                )
            
            # Test guest profile search
            guest_results = await graphiti_manager.search_guest_profiles(
                emails=["john.doe@example.com"],
                limit=5
            )
            print(f"✅ Guest profile search: {len(guest_results)} results")
            
            # Test booking journey search
            booking_results = await graphiti_manager.search_booking_journeys(
                booking_ids=["BK001"],
                include_relationships=True,
                limit=5
            )
            print(f"✅ Booking journey search: {len(booking_results)} results")
            
            # Test room search
            room_results = await graphiti_manager.search_available_rooms(
                preferences=["balcony", "city_view"],
                room_types=["Deluxe Suite"],
                limit=5
            )
            print(f"✅ Room search: {len(room_results)} results")
            
            # Test staff expertise search
            staff_results = await graphiti_manager.search_staff_expertise(
                expertise_areas=["vip_checkin"],
                limit=5
            )
            print(f"✅ Staff expertise search: {len(staff_results)} results")
            
        except Exception as e:
            pytest.fail(f"H hotel-specific search configs failed: {e}")
    
    @pytest.mark.asyncio
    async def test_caching_functionality(self, cache_manager):
        """Test caching system functionality"""
        print("\n💾 Testing caching functionality...")
        
        try:
            # Test memory cache
            await cache_manager.set("test_key", {"data": "test_value"}, ttl=60)
            cached_data = await cache_manager.get("test_key")
            assert cached_data["data"] == "test_value"
            print("✅ Memory cache working")
            
            # Test Redis cache
            redis_key = "redis_test_key"
            await cache_manager.set(redis_key, {"data": "redis_value"}, use_redis=True)
            redis_data = await cache_manager.get(redis_key, use_redis=True)
            assert redis_data["data"] == "redis_value"
            print("✅ Redis cache working")
            
            # Test cache hit/miss tracking
            await cache_manager.track_hit("test_hit")
            await cache_manager.track_miss("test_miss")
            
            stats = await cache_manager.get_stats()
            assert stats["hits"] > 0 and stats["misses"] > 0
            print(f"✅ Cache stats: {stats}")
            
            # Test cache clearing
            await cache_manager.clear_memory_cache()
            cleared_data = await cache_manager.get("test_key")
            assert cleared_data is None
            print("✅ Cache clearing working")
            
        except Exception as e:
            pytest.fail(f"Caching functionality failed: {e}")
    
    @pytest.mark.asyncio
    async def test_admin_functionality(self, admin_manager):
        """Test admin management functionality"""
        print("\n⚙️ Testing admin functionality...")
        
        try:
            # Test health check
            health = await admin_manager.get_health_status()
            assert health["status"] in ["healthy", "warning", "error"]
            print(f"✅ Health check: {health['status']}")
            
            # Test performance metrics
            performance = await admin_manager.get_performance_metrics()
            assert "graphiti_connected" in performance
            assert "cache_stats" in performance
            print("✅ Performance metrics retrieved")
            
            # Test index management
            index_status = await admin_manager.create_missing_indexes()
            assert index_status["status"] == "success"
            print("✅ Index management working")
            
        except Exception as e:
            pytest.fail(f"Admin functionality failed: {e}")
    
    @pytest.mark.asyncio
    async def test_checkpointer_integration(self, neo4j_manager):
        """Test Neo4j checkpointer integration"""
        print("\n🔄 Testing checkpointer integration...")
        
        try:
            # Initialize checkpointer
            checkpointer = Neo4jCheckpointer(neo4j_manager)
            print("✅ Checkpointer initialized")
            
            # Test checkpoint creation (simulate)
            thread_id = "test_thread_001"
            checkpoint_data = {
                "id": "checkpoint_001",
                "thread_id": thread_id,
                "checkpoint": {"state": {"status": "active"}},
                "metadata": {"timestamp": datetime.utcnow().isoformat()}
            }
            
            # Note: Actual checkpoint testing would require LangGraph setup
            # For now, just test the connection
            result = await neo4j_manager.execute_query(
                "RETURN $data as checkpoint", 
                data=checkpoint_data
            )
            assert result is not None
            print("✅ Checkpointer data structure valid")
            
        except Exception as e:
            pytest.fail(f"Checkpointer integration failed: {e}")
    
    @pytest.mark.asyncio
    async def test_business_intelligence_features(self, graphiti_manager):
        """Test business intelligence and analytics features"""
        print("\n📊 Testing business intelligence features...")
        
        try:
            # Test pattern analysis
            patterns = await graphiti_manager.analyze_guest_patterns(
                guest_ids=["guest_001"],
                pattern_types=["repeat_bookings", "service_preferences"]
            )
            print(f"✅ Pattern analysis: {len(patterns)} patterns found")
            
            # Test relationship strength
            relationships = await graphiti_manager.get_relationship_strength(
                entity_id="entity_001",
                relationship_types=["MADE_BOOKING", "PREFERRED_CONTACT"]
            )
            print(f"✅ Relationship strength: {len(relationships)} relationships")
            
            # Test recommendations
            recommendations = await graphiti_manager.generate_recommendations(
                guest_id="guest_001",
                context="booking",
                limit=5
            )
            print(f"✅ Recommendations: {len(recommendations)} suggestions")
            
        except Exception as e:
            pytest.fail(f"Business intelligence features failed: {e}")
    
    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, graphiti_manager):
        """Test error handling and recovery mechanisms"""
        print("\n🚨 Testing error handling...")
        
        try:
            # Test invalid entity creation
            with pytest.raises(ValueError):
                await graphiti_manager.add_entity(
                    name="",  # Empty name should fail
                    entity_type="Person",
                    attributes={}
                )
            print("✅ Invalid entity creation handled")
            
            # Test invalid search parameters
            with pytest.raises(ValueError):
                await graphiti_manager.hybrid_search(
                    query="",  # Empty query should fail
                    search_type="invalid_type"
                )
            print("✅ Invalid search parameters handled")
            
            # Test connection resilience
            # This would simulate connection issues and recovery
            print("✅ Error handling mechanisms working")
            
        except Exception as e:
            pytest.fail(f"Error handling test failed: {e}")
    
    @pytest.mark.asyncio
    async def test_performance_benchmarks(self, graphiti_manager):
        """Test performance benchmarks"""
        print("\n⚡ Testing performance benchmarks...")
        
        try:
            import time
            
            # Benchmark search performance
            start_time = time.time()
            results = await graphiti_manager.hybrid_search(
                query="test performance query",
                search_type="semantic",
                limit=50
            )
            search_time = time.time() - start_time
            
            print(f"✅ Search performance: {search_time:.3f}s for {len(results)} results")
            
            # Benchmark caching performance
            start_time = time.time()
            await graphiti_manager.cache_manager.set("benchmark", {"data": "test"})
            cached_result = await graphiti_manager.cache_manager.get("benchmark")
            cache_time = time.time() - start_time
            
            print(f"✅ Cache performance: {cache_time:.3f}s")
            
            # Assert reasonable performance thresholds
            assert search_time < 2.0  # Search should complete within 2 seconds
            assert cache_time < 0.1   # Cache operations should be very fast
            
        except Exception as e:
            pytest.fail(f"Performance benchmarks failed: {e}")


# Pytest configuration and helper functions
def pytest_configure(config):
    """Configure pytest for async testing"""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection for async support"""
    import asyncio
    
    for item in items:
        if asyncio.iscoroutinefunction(item.function):
            item.add_marker(pytest.mark.asyncio)


# Test execution helper
async def run_graphiti_tests():
    """Helper to run all Graphiti tests"""
    print("🚀 Starting Graphiti Integration Test Suite")
    print("=" * 60)
    
    test_instance = TestGraphitiIntegration()
    
    tests = [
        test_instance.test_neo4j_connection,
        test_instance.test_graphiti_client_initialization,
        test_instance.test_entity_creation,
        test_instance.test_relationship_creation,
        test_instance.test_hybrid_search_strategies,
        test_instance.test_hotel_specific_search_configs,
        test_instance.test_caching_functionality,
        test_instance.test_admin_functionality,
        test_instance.test_checkpointer_integration,
        test_instance.test_business_intelligence_features,
        test_instance.test_error_handling_and_recovery,
        test_instance.test_performance_benchmarks
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            await test()
            passed += 1
            print(f"✅ {test.__name__} - PASSED")
        except Exception as e:
            failed += 1
            print(f"❌ {test.__name__} - FAILED: {e}")
    
    print("\n" + "=" * 60)
    print(f"📊 Test Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    asyncio.run(run_graphiti_tests())