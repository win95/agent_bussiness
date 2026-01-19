# mock-data-generator/neo4j_integration/neo4j_connection_manager.py
"""
Neo4j connection manager for Hotel AI mock data generator
Enhanced connection management with retry logic, batch operations, and optimization
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime

from .base_generator import Neo4jConfig

logger = logging.getLogger(__name__)

class Neo4jConnectionManager:
    """Enhanced Neo4j connection manager for mock data generator"""
    
    def __init__(self, config: Neo4jConfig):
        self.config = config
        self.driver = None
        self.session = None
        self.transaction = None
        self.batch_size = 100
        self.max_retries = 3
        self.retry_delay = 2
        self.connection_timeout = 30
        
        # Connection pool management
        self.active_connections = []
        self.connection_pool_size = config.max_connection_pool_size
        self.max_connection_lifetime = config.max_connection_lifetime
        
        # Performance tracking
        self.query_stats = {
            "total_queries": 0,
            "failed_queries": 0,
            "avg_query_time": 0,
            "batch_operations": 0
        }
        
        # Health monitoring
        self.health_status = {
            "last_check": None,
            "is_healthy": False,
            "error_count": 0,
            "last_error": None
        }
    
    async def connect(self) -> bool:
        """Establish Neo4j connection with retry logic"""
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                from neo4j import GraphDatabase
                self.driver = GraphDatabase.driver(
                    self.config.uri,
                    auth=(self.config.username, self.config.password),
                    max_connection_lifetime=self.config.max_connection_lifetime,
                    max_connection_pool_size=self.config.max_connection_pool_size,
                    connection_acquisition_timeout=30,
                    keep_alive=True,
                    connection_timeout=self.connection_timeout
                )
                self.session = self.driver.session(database=self.config.database)
                
                # Test connection
                await self.session.run("RETURN 1 as test")
                
                logger.info(f"Neo4j connection established (attempt {attempt + 1})")
                self._update_health_status(True, "Connection established")
                return True
                
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Connection attempt {attempt + 1} failed: {e}. Retrying in {retry_delay}s...")
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error(f"Failed to connect to Neo4j after {max_retries} attempts: {e}")
                    self._update_health_status(False, f"Connection failed: {str(e)}")
                    return False
    
    async def create_constraints_if_not_exist(self) -> Dict[str, bool]:
        """Create necessary constraints for mock data"""
        constraints = {
            "hotel_id_unique": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (h:Hotel) REQUIRE h.id IS UNIQUE
            """,
            "room_id_unique": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (r:Room) REQUIRE r.id IS UNIQUE
            """,
            "guest_id_unique": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (g:Guest) REQUIRE g.id IS UNIQUE
            """,
            "employee_id_unique": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (e:Employee) REQUIRE e.id IS UNIQUE
            """,
            "reservation_id_unique": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (res:Reservation) REQUIRE res.id IS UNIQUE
            """,
            "mock_data_label": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (n:MockData) REQUIRE n.created_at IS UNIQUE
            """,
            "mock_namespace_unique": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (ns:Namespace) REQUIRE ns.id IS UNIQUE
            """,
            "session_id_unique": """
                CREATE CONSTRAINT IF NOT EXISTS FOR (s:MobileSession) REQUIRE s.id IS UNIQUE
            """
            "event_timestamp_index": """
                CREATE INDEX IF NOT EXISTS FOR (n:MockData) ON (n.created_at)
            """,
            "mock_label_index": """
                CREATE INDEX IF NOT EXISTS FOR (n:MockData) ON (n.mock_data)
                """,
            "created_at_index": """
                CREATE INDEX IF NOT EXISTS FOR (n:MobileSession) ON (s.created_at)
                """,
            "guest_email_index": """
                CREATE INDEX IF NOT EXISTS FOR (g:Guest) ON (g.email)
                """,
            "guest_loyalty_index": """
                CREATE INDEX IF NOT EXISTS FOR (g:Guest) ON (g.loyalty_tier)
                """,
            "employee_department_index": """
                CREATE INDEX IF NOT EXISTS FOR (e:Employee) ON (e.department_id)
                """,
            "employee_status_index": """
                CREATE INDEX IF NOT EXISTS FOR (e:Employee) ON (e.status)
                """,
            "room_type_index": """
                CREATE INDEX IF NOT EXISTS FOR (r:Room) ON (r.room_type)
                """,
            "room_status_index": """
                CREATE INDEX IF NOT EXISTS FOR (r:Room) ON (r.status)
                """,
            "reservation_date_index": """
                CREATE INDEX IF NOT EXISTS FOR (res:Reservation) ON (res.check_in_date)
                """
        }
        
        results = {}
        for constraint_name, constraint_query in constraints.items():
            try:
                start_time = datetime.now()
                await self.session.run(constraint_query)
                execution_time = (datetime.now() - start_time).total_seconds()
                
                results[constraint_name] = {
                    "success": True,
                    "execution_time": execution_time
                }
                logger.info(f"✅ Created constraint: {constraint_name} ({execution_time:.2f}s)")
                self._update_query_stats("constraint_creation", execution_time)
                
            except Exception as e:
                if "already exists" not in str(e).lower():
                    results[constraint_name] = {
                        "success": False,
                        "error": str(e),
                        "execution_time": 0
                    }
                    logger.error(f"❌ Failed to create constraint {constraint_name}: {e}")
                    self._update_health_status(False, f"Constraint creation failed: {str(e)}")
                else:
                    results[constraint_name] = {
                        "success": True,
                        "note": "Already exists"
                    }
                    logger.info(f"ℹ️ Constraint {constraint_name} already exists")
                    self._update_query_stats("constraint_creation", 0)
        
        return results
    
    async def create_indexes_if_not_exist(self) -> Dict[str, bool]:
        """Create necessary indexes for performance"""
        indexes = {
            "guest_email_index": """
                CREATE INDEX IF NOT EXISTS FOR (g:Guest) ON (g.email)
            """,
            "guest_loyalty_index": """
                CREATE INDEX IF NOT EXISTS FOR (g:Guest) ON (g.loyalty_tier)
            """,
            "employee_department_index": """
                CREATE INDEX IF NOT EXISTS FOR (e:Employee) ON (e.department_id)
                """,
            "employee_status_index": """
                CREATE INDEX IF NOT EXISTS FOR (e:Employee) ON (e.status)
                """,
            "room_type_index": """
                CREATE INDEX IF NOT EXISTS FOR (r:Room) ON (r.room_type)
                """,
            "room_status_index": """
                CREATE INDEX IF NOT EXISTS FOR (r:Room) ON (r.status)
                """,
            "reservation_date_index": """
                CREATE INDEX IF NOT EXISTS FOR (res:Reservation) ON (res.check_in_date)
                """,
            "session_timestamp_index": """
                CREATE INDEX IF NOT EXISTS FOR (s:MobileSession) ON (s.created_at)
                """,
            "event_timestamp_index": """
                CREATE INDEX IF NOT EXISTS FOR (ae:AppEvent) ON (ae.timestamp)
                """
        }
        
        results = {}
        for index_name, index_query in indexes.items():
            try:
                start_time = datetime.now()
                await self.session.run(index_query)
                execution_time = (datetime.now() - start_time).total_seconds()
                
                results[index_name] = {
                    "success": True,
                    "execution_time": execution_time
                }
                logger.info(f"✅ Created index: {index_name} ({execution_time:.2f}s)")
                self._update_query_stats("index_creation", execution_time)
                
            except Exception as e:
                if "already exists" not in str(e).lower():
                    results[index_name] = {
                        "success": False,
                        "error": str(e),
                        "execution_time": 0
                    }
                    logger.error(f"❌ Failed to create index {index_name}: {e}")
                    self._update_health_status(False, f"Index creation failed: {str(e)}")
                else:
                    results[index_name] = {
                        "success": True,
                        "note": "Already exists"
                    }
                    logger.info(f"ℹ️ Index {index_name} already exists")
                    self._update_query_stats("index_creation", 0)
        
        return results
    
    async def bulk_create_nodes(self, node_type: str, nodes: List[Dict[str, Any]]) -> int:
        """Efficient bulk node creation with batching"""
        if not nodes:
            return 0
        
        total_created = 0
        batch_count = 0
        
        # Process in batches to avoid memory issues
        for i in range(0, len(nodes), self.batch_size):
            batch = nodes[i:i + self.batch_size]
            
            query = f"""
            UNWIND $nodes AS node_data
            CREATE (n:{node_type} $props)
            RETURN count(n) as created
            """
            
            try:
                start_time = datetime.now()
                result = await self.session.run(query, nodes=batch)
                batch_created = result.single()["created"]
                execution_time = (datetime.now() - start_time).total_seconds()
                
                total_created += batch_created
                batch_count += 1
                
                logger.info(f"✅ Created {batch_created} {node_type} nodes (batch {batch_count}) ({execution_time:.2f}s)")
                self._update_query_stats("bulk_node_creation", execution_time)
                
            except Exception as e:
                logger.error(f"❌ Failed to create {node_type} batch {batch_count}: {e}")
                self._update_health_status(False, f"Node creation failed: {str(e)}")
        
        logger.info(f"✅ Total {total_created} {node_type} nodes created in {batch_count} batches")
        self._update_query_stats("bulk_node_creation", total_created * self.batch_size)
        return total_created
    
    async def bulk_create_relationships(self, relationship_query: str, params: List[Dict[str, Any]]) -> int:
        """Efficient bulk relationship creation"""
        if not params:
            return 0
        
        total_created = 0
        batch_count = 0
        
        # Process in batches to avoid memory issues
        for i in range(0, len(params), self.batch_size):
            batch = params[i:i + self.batch_size]
            
            try:
                start_time = datetime.now()
                result = await self.session.run(relationship_query, batch)
                batch_created = result.consume().counters.updates_created
                execution_time = (datetime.now() - start_time).total_seconds()
                
                total_created += batch_created
                batch_count += 1
                
                logger.info(f"✅ Created {batch_created} relationships (batch {batch_count}) ({execution_time:.2f}s)")
                self._update_query_stats("bulk_relationship_creation", execution_time)
                
            except Exception as e:
                logger.error(f"❌ Failed to create relationship batch {batch_count}: {e}")
                self._update_health_status(False, f"Relationship creation failed: {str(e)}")
        
        logger.info(f"✅ Total {total_created} relationships created in {batch_count} batches")
        self._update_query_stats("bulk_relationship_creation", total_created * self.batch_size)
        return total_created
    
    async def add_mock_data_labels(self, namespace_name: str = "MOCK_DATA"):
        """Add mock data namespace labels to all created nodes"""
        label_query = f"""
        MATCH (n)
        WHERE n.created_at >= datetime() - duration('PT1H')
        SET n:MockData, n.mock_data = true, n.mock_namespace = $namespace
        RETURN count(n) as labeled
        """
        
        try:
            start_time = datetime.now()
            result = await self.session.run(label_query, namespace=namespace_name)
            labeled_count = result.single()["labeled"]
            execution_time = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"✅ Labeled {labeled_count} nodes with MockData namespace: {namespace_name} ({execution_time:.2f}s)")
            self._update_query_stats("data_labeling", execution_time)
            
            return labeled_count
            
        except Exception as e:
            logger.error(f"❌ Failed to add mock data labels: {e}")
            self._update_health_status(False, f"Data labeling failed: {str(e)}")
            return 0
    
    async def create_data_boundaries(self):
        """Create boundaries between mock and production data"""
        boundary_query = f"""
        // Create mock namespace for isolation
        CREATE (mock_namespace:Namespace {{
            id: 'MOCK_DATA',
            name: 'Mock Hotel Data',
            created_at: datetime(),
            purpose: 'Testing & Demonstration'
        }})
        
        // Create boundary relationships
        MATCH (md:MockData)-[:CONTAINS]->(n)
        WHERE NOT (n)-[:BOUNDARY_TO]-(:Boundary)
        CREATE (md)-[:CREATED_BOUNDARY]-(b:Boundary {{type: $boundary_type}})
        SET b.description = $description,
            b.created_at = datetime()
        
        RETURN count(b) as created
        """
        
        boundary_types = [
            "TIME_BASED", "LABEL_BASED", "QUERY_BASED", "PERMISSION_BASED"
        ]
        
        boundary_descriptions = {
            "TIME_BASED": "Data generated at specific timestamp",
            "LABEL_BASED": "Data with mock label",
            "QUERY_BASED": "Data accessible via specific queries",
            "PERMISSION_BASED": "Data with specific permissions"
        }
        
        total_created = 0
        for boundary_type in boundary_types:
            try:
                start_time = datetime.now()
                result = await self.session.run(
                    boundary_query,
                    boundary_type=boundary_type,
                    description=boundary_descriptions[boundary_type]
                )
                created = result.consume().counters.updates_created
                total_created += created
                execution_time = (datetime.now() - start_time).total_seconds()
                
                logger.info(f"✅ Created {created} {boundary_type} boundaries ({execution_time:.2f}s)")
                self._update_query_stats("boundary_creation", execution_time)
                
            except Exception as e:
                logger.error(f"❌ Failed to create {boundary_type} boundaries: {e}")
                self._update_health_status(False, f"Boundary creation failed: {str(e)}")
        
        logger.info(f"✅ Created {total_created} data boundaries for isolation")
        return total_created
    
    async def backup_current_data(self, backup_path: str) -> Optional[str]:
        """Export current mock data before refresh"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"{backup_path}/mock_data_backup_{timestamp}.cypher"
            
            # Export all mock data
            export_query = """
            MATCH (n) WHERE n.mock_data = true
            OPTIONAL MATCH (n)-[r*]->(related)
            RETURN n, collect(related) as relationships
            """
            
            result = await self.session.run(export_query)
            
            # Format as Cypher
            cypher_content = []
            cypher_content.append(f"-- Hotel AI Mock Data Backup - {timestamp}")
            cypher_content.append(f"-- Total nodes: {len(result)}")
            
            for record in result:
                node = record["n"]
                relationships = record.get("relationships", [])
                
                # Create node with properties
                props = []
                for key, value in node.items():
                    if isinstance(value, str):
                        escaped_value = value.replace("'", "\\'")
                        props.append(f"{key}: '{escaped_value}'")
                    elif isinstance(value, (int, float)):
                        props.append(f"{key}: {value}")
                    elif isinstance(value, bool):
                        props.append(f"{key}: {str(value).lower()}")
                    elif value is not None:
                        continue  # Skip None values
                
                cypher_content.append(f"CREATE (n:MockData {', '.join(props)})}")
                
                # Create relationships
                for rel in relationships:
                    for rel_type, rel_data in rel.items():
                        target_id = rel_data.get("id")
                        if target_id:
                            target_props = []
                            for key, value in rel_data.items():
                                if isinstance(value, str):
                                    escaped_value = value.replace("'", "\\'")
                                    target_props.append(f"{key}: '{escaped_value}'")
                                elif isinstance(value, (int, float)):
                                    target_props.append(f"{key}: {value}")
                                elif value is not None:
                                    continue
                            
                            cypher_content.append(f"MATCH (n) WHERE n.id = '{node['id']}")
                            cypher_content.append(f"CREATE (n)-[:{rel_type}]->(t:MockData {{id: '{target_id}', {', '.join(target_props)}}}")
                            cypher_content.append(f")")
            
            cypher_content.append("\n-- Re-enable mock data after restore")
            cypher_content.append("MATCH (n) SET n.mock_data = true")
            
            # Write to file
            with open(backup_filename, 'w') as f:
                for line in cypher_content:
                    f.write(line + "\n")
            
            logger.info(f"✅ Backup created: {backup_filename}")
            return backup_filename
            
        except Exception as e:
            logger.error(f"❌ Backup creation failed: {e}")
            return None
    
    async def clear_existing_mock_data(self) -> int:
        """Clear existing mock data"""
        try:
            # Clear mock labels and properties
            clear_query = """
            MATCH (n:MockData)
            REMOVE n.mock_data, n.mock_namespace
            RETURN count(n) as cleared
            """
            
            result = await self.session.run(clear_query)
            cleared_count = result.single()["cleared"]
            
            # Clear relationships between mock data
            clear_rel_query = """
            MATCH (n1:MockData)-[r*]->(n2:MockData)
            DELETE (n1)-[r*]->(n2)
            RETURN count(n2) as cleared
            """
            
            result = await self.session.run(clear_rel_query)
            cleared_relationships = result.consume().counters.updates_deleted
            total_cleared = cleared_count + cleared_relationships
            
            logger.info(f"✅ Cleared {total_cleared} mock data items and relationships")
            return total_cleared
            
        except Exception as e:
            logger.error(f"❌ Data clearing failed: {e}")
            return 0
    
    def _update_query_stats(self, operation_type: str, execution_time: float):
        """Update query performance statistics"""
        self.query_stats["total_queries"] += 1
        if execution_time > 0:
            avg_time = (
                (self.query_stats["avg_query_time"] * (self.query_stats["total_queries"] - 1) + execution_time
            ) / self.query_stats["total_queries"]
            self.query_stats["avg_query_time"] = avg_time
        
        if operation_type not in self.query_stats:
            self.query_stats[operation_type] = {
                "count": 0,
                "total_time": 0
            }
        
        self.query_stats[operation_type]["count"] += 1
        self.query_stats[operation_type]["total_time"] += execution_time
        
        # Update health based on recent performance
        if execution_time > 5.0:  # 5 seconds threshold
            self._update_health_status(False, f"Slow query: {operation_type} took {execution_time:.2f}s")
    
    def _update_health_status(self, is_healthy: bool, message: str):
        """Update connection health status"""
        self.health_status["is_healthy"] = is_healthy
        self.health_status["last_check"] = datetime.now().isoformat()
        
        if not is_healthy:
            self.health_status["error_count"] += 1
            self.health_status["last_error"] = message
        
        logger.info(f"Health status: {'Healthy' if is_healthy else 'Unhealthy'} - {message}")
    
    async def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        return {
            "config": {
                "uri": self.config.uri,
                "database": self.config.database,
                "max_connection_pool_size": self.connection_pool_size,
                "max_connection_lifetime": self.max_connection_lifetime
            },
            "health": self.health_status,
            "query_stats": self.query_stats,
            "active_connections": len(self.active_connections),
            "connection_pool_utilization": f"{len(self.active_connections)}/{self.connection_pool_size}",
            "uptime_seconds": (datetime.now() - datetime.now()).total_seconds() if self.health_status["last_check"] else 0
        }
    
    async def run_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check"""
        health_check = {
            "timestamp": datetime.now().isoformat(),
            "connection_test": False,
            "query_performance": False,
            "constraint_status": {},
            "index_status": {},
            "data_integrity": False
        }
        
        # Test basic connectivity
        try:
            await self.session.run("RETURN 1 as test")
            health_check["connection_test"] = True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            health_check["connection_error"] = str(e)
        
        # Test constraint status
        constraint_query = "SHOW CONSTRAINTS"
        try:
            constraints = await self.session.run(constraint_query)
            health_check["constraint_status"] = {
                "total_constraints": len(constraints),
                "healthy": True
            }
        except Exception as e:
            logger.error(f"Constraint check failed: {e}")
            health_check["constraint_error"] = str(e)
        
        # Test index status
        index_query = "SHOW INDEXES"
        try:
            indexes = await self.session.run(index_query)
            health_check["index_status"] = {
                "total_indexes": len(indexes),
                "healthy": True
            }
        except Exception as e:
            logger.error(f"Index check failed: {e}")
            health_check["index_error"] = str(e)
        
        # Data integrity check
        integrity_query = """
        MATCH (n:MockData)
        OPTIONAL MATCH (n)-[:HAS_RELATION]->(related)
        WHERE n.mock_data = true
        WITH n, related, count(related) as rel_count
        RETURN n.id, rel_count,
               CASE WHEN rel_count = 0 THEN 'isolated'
               WHEN rel_count > 0 THEN 'connected'
               ELSE 'has_relationships' END as integrity_status
        """
        
        try:
            result = await self.session.run(integrity_query)
            
            isolated_count = sum(1 for record in result if record["integrity_status"] == "isolated")
            connected_count = len(result) - isolated_count
            has_issues = isolated_count > 0
            
            health_check["data_integrity"] = {
                "total_nodes": len(result),
                "isolated_nodes": isolated_count,
                "connected_nodes": connected_count,
                "issues_detected": has_issues,
                "healthy": not has_issues
            }
        except Exception as e:
            logger.error(f"Data integrity check failed: {e}")
            health_check["integrity_error"] = str(e)
        
        # Update health status
        overall_health = (
            health_check["connection_test"] and
            health_check["constraint_status"]["healthy"] and
            health_check["index_status"]["healthy"] and
            health_check["data_integrity"]["healthy"]
        )
        
        self._update_health_status(overall_health, f"Health check completed")
        
        return health_check
    
    async def close(self):
        """Close connection and perform cleanup"""
        try:
            if self.transaction:
                await self.transaction.rollback()
            
            if self.session:
                await self.session.close()
            
            if self.driver:
                await self.driver.close()
            
            logger.info("Neo4j connection closed")
            
        except Exception as e:
            logger.error(f"Error during connection cleanup: {e}")
            self._update_health_status(False, f"Cleanup error: {str(e)}")
        
        self.driver = None
        self.session = None
        self.transaction = None
        self.active_connections = []