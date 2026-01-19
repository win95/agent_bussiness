#!/usr/bin/env python3
"""
Neo4j Migration QA Test Runner
Executes comprehensive tests to validate PostgreSQL to Neo4j migration.
"""

import asyncio
import sys
import os
import logging
from datetime import datetime

# Add app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'hotel-ai-app'))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class QATestRunner:
    """QA test runner for Neo4j migration"""
    
    def __init__(self):
        self.test_results = {
            "passed": 0,
            "failed": 0,
            "errors": [],
            "details": []
        }
    
    async def run_test(self, test_name: str, test_func):
        """Run a single test and record results"""
        try:
            logger.info(f"Running test: {test_name}")
            await test_func()
            self.test_results["passed"] += 1
            self.test_results["details"].append(f"✅ {test_name}: PASSED")
            logger.info(f"✅ {test_name}: PASSED")
        except Exception as e:
            self.test_results["failed"] += 1
            error_msg = f"❌ {test_name}: FAILED - {str(e)}"
            self.test_results["errors"].append(error_msg)
            self.test_results["details"].append(error_msg)
            logger.error(f"❌ {test_name}: FAILED - {str(e)}")
    
    async def test_neo4j_connectivity(self):
        """Test Neo4j connectivity"""
        from app.core.neo4j_db import neo4j_manager
        
        connected = await neo4j_manager.verify_connectivity()
        if not connected:
            raise Exception("Neo4j is not accessible")
        
        # Test basic query
        session = neo4j_manager.get_session()
        result = await session.run("RETURN 1 as test")
        record = await result.single()
        await session.close()
        
        if record["test"] != 1:
            raise Exception("Basic query failed")
    
    async def test_agent_creation(self):
        """Test agent creation and retrieval"""
        from app.agents.neo4j_agent_manager import Neo4jAgentManager
        from app.core.neo4j_schemas import AgentStatus
        
        manager = Neo4jAgentManager()
        
        # Create agent
        agent_id = await manager.create_agent(
            erp_agent_id="QA_TEST_001",
            erp_type="erpnext",
            name="QA Test Agent",
            group_names=["test_group"],
            permissions=["read"],
            status=AgentStatus.READY
        )
        
        if not agent_id:
            raise Exception("Failed to create agent")
        
        # Get agent details
        agent = await manager.get_agent_by_erp_id("QA_TEST_001")
        if not agent or agent["name"] != "QA Test Agent":
            raise Exception("Agent not found or incorrect data")
        
        # Test status update
        success = await manager.update_agent_status(
            erp_agent_id="QA_TEST_001",
            status=AgentStatus.BUSY
        )
        
        if not success:
            raise Exception("Failed to update agent status")
        
        # Verify status update
        status = await manager.get_agent_status("QA_TEST_001")
        if status != AgentStatus.BUSY.value:
            raise Exception("Agent status not updated correctly")
    
    async def test_group_management(self):
        """Test agent group management"""
        from app.agents.neo4j_agent_manager import Neo4jAgentManager
        
        manager = Neo4jAgentManager()
        
        # Create agent
        agent_id = await manager.create_agent(
            erp_agent_id="QA_GROUP_TEST",
            erp_type="erpnext",
            name="QA Group Test",
            group_names=["original_group"],
            permissions=["read"],
            status="ready"
        )
        
        # Add to new group
        success = await manager.add_agent_to_group("QA_GROUP_TEST", "new_test_group")
        if not success:
            raise Exception("Failed to add agent to group")
        
        # Check groups
        groups = await manager.get_agent_groups("QA_GROUP_TEST")
        if "new_test_group" not in groups:
            raise Exception("Agent not added to group correctly")
        
        # Remove from group
        success = await manager.remove_agent_from_group("QA_GROUP_TEST", "new_test_group")
        if not success:
            raise Exception("Failed to remove agent from group")
        
        # Verify removal
        groups = await manager.get_agent_groups("QA_GROUP_TEST")
        if "new_test_group" in groups:
            raise Exception("Agent not removed from group correctly")
    
    async def test_checkpointer_functionality(self):
        """Test Neo4j checkpointer for LangGraph"""
        from app.workflows.neo4j_checkpointer import Neo4jCheckpointSaver
        
        checkpointer = Neo4jCheckpointSaver()
        await checkpointer.setup()
        
        # Test checkpoint storage
        config = {"thread_id": f"test_thread_{datetime.now().timestamp()}"}
        checkpoint = {
            "id": "qa_test_checkpoint",
            "step": 1,
            "data": {"test": "value", "timestamp": datetime.now().isoformat()}
        }
        metadata = {"source": "qa_test", "version": "1.0"}
        
        # Store checkpoint
        updated_config = await checkpointer.aput(config, checkpoint, metadata)
        if not updated_config.get("checkpoint_id"):
            raise Exception("Failed to store checkpoint")
        
        # Retrieve checkpoint
        retrieved = await checkpointer.aget(updated_config)
        if not retrieved or retrieved["id"] != checkpoint["id"]:
            raise Exception("Failed to retrieve checkpoint")
        
        if retrieved["data"]["test"] != "value":
            raise Exception("Checkpoint data corrupted")
    
    async def test_schema_validation(self):
        """Test Neo4j schema creation and validation"""
        from app.core.neo4j_schemas import NodeFactory, AgentStatus
        
        # Test agent node creation
        agent_data = NodeFactory.create_agent_node(
            id="test-agent-123",
            erp_agent_id="ERP_TEST_123",
            erp_type="erpnext",
            name="Schema Test Agent",
            group_names=["validation_test"],
            permissions=["read"],
            status=AgentStatus.READY
        )
        
        required_fields = ["id", "erp_agent_id", "erp_type", "name", "status"]
        for field in required_fields:
            if field not in agent_data["properties"]:
                raise Exception(f"Missing required field: {field}")
        
        if agent_data["properties"]["status"] != AgentStatus.READY.value:
            raise Exception("Status not properly set")
    
    async def test_performance_benchmarks(self):
        """Test basic performance benchmarks"""
        from app.agents.neo4j_agent_manager import Neo4jAgentManager
        from app.core.neo4j_schemas import AgentStatus
        import time
        
        manager = Neo4jAgentManager()
        
        # Create test data
        start_time = time.time()
        agent_ids = []
        for i in range(5):
            agent_id = await manager.create_agent(
                erp_agent_id=f"PERF_TEST_{i:03d}",
                erp_type="erpnext",
                name=f"Performance Agent {i}",
                group_names=["performance_test"],
                permissions=["read"],
                status=AgentStatus.READY
            )
            agent_ids.append(agent_id)
        
        creation_time = time.time() - start_time
        
        # Test query performance
        start_time = time.time()
        ready_agents = await manager.find_ready_agents("performance_test", limit=10)
        query_time = time.time() - start_time
        
        if len(ready_agents) < 5:
            raise Exception("Not all test agents found")
        
        # Performance thresholds
        if creation_time > 10:  # Should create 5 agents in under 10 seconds
            raise Exception(f"Agent creation too slow: {creation_time}s")
        
        if query_time > 2:  # Should query in under 2 seconds
            raise Exception(f"Agent query too slow: {query_time}s")
    
    async def test_data_integrity(self):
        """Test data integrity and relationships"""
        from app.core.neo4j_db import get_neo4j_session
        
        # Create test relationship structure
        async with get_neo4j_session() as session:
            user_id = f"user-{datetime.now().timestamp()}"
            chat_id = f"chat-{datetime.now().timestamp()}"
            
            # Create nodes
            await session.run("""
                CREATE (u:User {user_id: $user_id, name: 'Test User'})
                CREATE (c:Chat {id: $chat_id, question: 'Test question'})
            """, user_id=user_id, chat_id=chat_id)
            
            # Create relationship
            await session.run("""
                MATCH (u:User {user_id: $user_id}), (c:Chat {id: $chat_id})
                MERGE (u)-[:PARTICIPATES_IN]->(c)
            """, user_id=user_id, chat_id=chat_id)
            
            # Verify relationship exists
            result = await session.run("""
                MATCH (u:User {user_id: $user_id})-[:PARTICIPATES_IN]->(c:Chat {id: $chat_id})
                RETURN count(*) as count
            """, user_id=user_id, chat_id=chat_id)
            
            record = await result.single()
            if record["count"] == 0:
                raise Exception("Relationship not created correctly")
    
    async def run_all_tests(self):
        """Run all QA tests"""
        logger.info("Starting Neo4j Migration QA Tests...")
        
        # Define test suite
        test_suite = [
            ("Neo4j Connectivity", self.test_neo4j_connectivity),
            ("Agent Creation & Management", self.test_agent_creation),
            ("Group Management", self.test_group_management),
            ("Checkpointer Functionality", self.test_checkpointer_functionality),
            ("Schema Validation", self.test_schema_validation),
            ("Performance Benchmarks", self.test_performance_benchmarks),
            ("Data Integrity", self.test_data_integrity)
        ]
        
        # Run all tests
        for test_name, test_func in test_suite:
            await self.run_test(test_name, test_func)
        
        # Generate report
        self.generate_report()
    
    def generate_report(self):
        """Generate QA test report"""
        total_tests = self.test_results["passed"] + self.test_results["failed"]
        pass_rate = (self.test_results["passed"] / total_tests * 100) if total_tests > 0 else 0
        
        report = f"""
# Neo4j Migration QA Test Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Summary
- **Total Tests**: {total_tests}
- **Passed**: {self.test_results["passed"]}
- **Failed**: {self.test_results["failed"]}
- **Pass Rate**: {pass_rate:.1f}%

## Test Results
"""
        
        for detail in self.test_results["details"]:
            report += f"- {detail}\n"
        
        if self.test_results["errors"]:
            report += "\n## Errors\n"
            for error in self.test_results["errors"]:
                report += f"- {error}\n"
        
        # Overall status
        if self.test_results["failed"] == 0:
            report += "\n## Overall Status: ✅ ALL TESTS PASSED\n"
        else:
            report += "\n## Overall Status: ❌ SOME TESTS FAILED\n"
        
        # Save report
        with open("/home/global/PycharmProjects/Hotel-ai/QA_TEST_REPORT.md", "w") as f:
            f.write(report)
        
        # Print summary
        print("\n" + "="*60)
        print("NEO4J MIGRATION QA TEST RESULTS")
        print("="*60)
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {self.test_results['passed']}")
        print(f"Failed: {self.test_results['failed']}")
        print(f"Pass Rate: {pass_rate:.1f}%")
        print("="*60)
        
        if self.test_results["failed"] == 0:
            print("🎉 ALL TESTS PASSED! Migration is ready for production.")
        else:
            print("⚠️  Some tests failed. Review errors before deployment.")
        
        print(f"\nDetailed report saved to: QA_TEST_REPORT.md")
        
        return self.test_results["failed"] == 0


async def main():
    """Main QA test runner"""
    print("🚀 Starting Neo4j Migration QA Tests...")
    
    # Check if Neo4j is running
    try:
        from app.core.neo4j_db import neo4j_manager
        if not await neo4j_manager.verify_connectivity():
            print("❌ Neo4j is not accessible. Please start Neo4j first:")
            print("   docker-compose up neo4j -d")
            return 1
    except Exception as e:
        print(f"❌ Failed to connect to Neo4j: {e}")
        return 1
    
    # Run QA tests
    runner = QATestRunner()
    success = await runner.run_all_tests()
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)