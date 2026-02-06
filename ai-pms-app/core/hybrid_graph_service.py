"""
Hybrid Graph Service - Smart Query Routing
Intelligently routes between OGM and raw Cypher for optimal performance
"""

import logging
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from enum import Enum

try:
    from pyneo4j_ogm import OGM
    PYNEO4J_OGM_AVAILABLE = True
except ImportError:
    PYNEO4J_OGM_AVAILABLE = False
    OGM = None
    print("Warning: pyneo4j_ogm not available, using fallback mode")
from core.neo4j_db import neo4j_manager
from core.neo4j_ogm import neo4j_ogm_manager
try:
    from models.graph.repositories import (
        AgentRepository, StaffAgentRepository, GroupRepository, 
        DepartmentRepository, SkillRepository
    )
    from models.graph.nodes import Agent, StaffAgent, Group, Department, Skill
    MODELS_AVAILABLE = True
except ImportError:
    MODELS_AVAILABLE = False
    AgentRepository = StaffAgentRepository = GroupRepository = None
    DepartmentRepository = SkillRepository = None
    Agent = StaffAgent = Group = Department = Skill = None
    print("Warning: Graph models not available, using fallback mode")

logger = logging.getLogger(__name__)


class QueryComplexity(Enum):
    """Query complexity levels for routing decisions"""
    SIMPLE = "simple"          # Basic CRUD, single node operations
    MEDIUM = "medium"          # Single relationships, simple aggregations
    COMPLEX = "complex"        # Multi-hop traversals, aggregations, analytics
    ANALYTICAL = "analytical"  # Complex analytics, APOC/GDS features


class HybridGraphService:
    """
    Hybrid graph service that intelligently routes between OGM and raw Cypher.
    Provides the best of both worlds: OGM simplicity for simple operations,
    raw Cypher performance for complex queries.
    """
    
    def __init__(self):
        self.ogm = None
        self.neo4j_manager = neo4j_manager
        self.ogm_manager = neo4j_ogm_manager
        
        # Initialize repositories
        self.agent_repo = None
        self.staff_agent_repo = None
        self.group_repo = None
        self.department_repo = None
        self.skill_repo = None
        
        # Query routing rules
        self._setup_routing_rules()
        
        # Performance tracking
        self.query_stats = {
            "ogm_queries": 0,
            "cypher_queries": 0,
            "ogm_failures": 0,
            "cypher_fallbacks": 0,
            "total_queries": 0
        }

    async def initialize(self):
        """Initialize the hybrid service"""
        await self.ogm_manager.initialize()
        self.ogm = self.ogm_manager.ogm
        
        # Initialize repositories
        from models.graph.repositories import repository_factory
        await repository_factory.initialize()
        
        self.agent_repo = repository_factory.get_repository("agent")
        self.staff_agent_repo = repository_factory.get_repository("staff_agent")
        self.group_repo = repository_factory.get_repository("group")
        self.department_repo = repository_factory.get_repository("department")
        self.skill_repo = repository_factory.get_repository("skill")
        
        logger.info("Hybrid Graph Service initialized successfully")

    def _setup_routing_rules(self):
        """Setup query routing rules based on complexity"""
        self.routing_rules = {
            # Simple operations - use OGM
            QueryComplexity.SIMPLE: [
                "create_agent",
                "find_by_id", 
                "update_agent",
                "delete_agent",
                "find_ready_agents"
            ],
            
            # Medium complexity - try OGM first, fallback to Cypher
            QueryComplexity.MEDIUM: [
                "find_staff_by_department",
                "add_skill",
                "find_by_skill",
                "get_agent_status_distribution"
            ],
            
            # Complex operations - use raw Cypher directly
            QueryComplexity.COMPLEX: [
                "portfolio_analytics",
                "multi_hop_traversal",
                "complex_aggregation"
            ],
            
            # Analytical operations - always use raw Cypher
            QueryComplexity.ANALYTICAL: [
                "tenant_satisfaction_analytics",
                "temporal_maintenance_analysis",
                "checkpoint_version_management",
                "index_statistics"
            ]
        }

    def _determine_query_complexity(self, operation: str, **kwargs) -> QueryComplexity:
        """Determine query complexity based on operation and parameters"""
        
        # Complex analytical queries
        if operation in self.routing_rules[QueryComplexity.ANALYTICAL]:
            return QueryComplexity.ANALYTICAL
            
        # Complex traversals with multiple relationships
        if "multi_hop" in operation or "analytics" in operation:
            return QueryComplexity.COMPLEX
            
        # Queries with complex aggregations
        if kwargs.get("aggregation") or "count_distinct" in operation:
            return QueryComplexity.COMPLEX
            
        # Simple CRUD operations
        if operation in self.routing_rules[QueryComplexity.SIMPLE]:
            return QueryComplexity.SIMPLE
            
        # Default to medium complexity
        return QueryComplexity.MEDIUM

    async def execute_query(self, operation: str, **kwargs) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Smart query execution based on complexity analysis.
        Automatically routes between OGM and raw Cypher.
        """
        complexity = self._determine_query_complexity(operation, **kwargs)
        self.query_stats["total_queries"] += 1
        
        try:
            if complexity == QueryComplexity.SIMPLE:
                return await self._execute_ogm(operation, **kwargs)
            elif complexity == QueryComplexity.MEDIUM:
                return await self._execute_with_fallback(operation, **kwargs)
            elif complexity in [QueryComplexity.COMPLEX, QueryComplexity.ANALYTICAL]:
                return await self._execute_cypher(operation, **kwargs)
            else:
                raise ValueError(f"Unknown query complexity: {complexity}")
                
        except Exception as e:
            logger.error(f"Query execution failed for {operation}: {e}")
            raise

    async def _execute_ogm(self, operation: str, **kwargs):
        """Execute operation using OGM"""
        self.query_stats["ogm_queries"] += 1
        
        try:
            if operation == "create_agent":
                return await self.agent_repo.create(kwargs.get("entity"))
            elif operation == "find_by_id":
                return await self.agent_repo.find_by_id(kwargs.get("entity_id"))
            elif operation == "update_agent":
                return await self.agent_repo.update(kwargs.get("entity_id"), kwargs.get("updates"))
            elif operation == "delete_agent":
                return await self.agent_repo.delete(kwargs.get("entity_id"))
            elif operation == "find_ready_agents":
                return await self.agent_repo.find_ready_agents(
                    kwargs.get("group"), 
                    kwargs.get("limit", 5)
                )
            else:
                raise ValueError(f"Unknown OGM operation: {operation}")
                
        except Exception as e:
            self.query_stats["ogm_failures"] += 1
            logger.warning(f"OGM operation failed: {operation} - {e}")
            raise

    async def _execute_with_fallback(self, operation: str, **kwargs):
        """Execute with OGM first, fallback to Cypher"""
        try:
            # Try OGM first
            result = await self._execute_ogm(operation, **kwargs)
            return result
            
        except Exception as e:
            logger.warning(f"OGM failed, falling back to Cypher for {operation}: {e}")
            self.query_stats["cypher_fallbacks"] += 1
            
            # Fallback to raw Cypher
            return await self._execute_cypher(operation, **kwargs)

    async def _execute_cypher(self, operation: str, **kwargs):
        """Execute operation using raw Cypher"""
        self.query_stats["cypher_queries"] += 1
        
        # Complex queries that must use raw Cypher
        if operation == "portfolio_analytics":
            return await self._portfolio_analytics(**kwargs)
        elif operation == "find_staff_by_department":
            return await self._find_staff_by_department_cypher(**kwargs)
        elif operation == "tenant_satisfaction_analytics":
            return await self._tenant_satisfaction_analytics(**kwargs)
        elif operation == "temporal_maintenance_analysis":
            return await self._temporal_maintenance_analysis(**kwargs)
        elif operation == "add_skill":
            return await self._add_skill_cypher(**kwargs)
        elif operation == "checkpoint_version_management":
            return await self._checkpoint_version_management(**kwargs)
        elif operation == "index_statistics":
            return await self._index_statistics(**kwargs)
        else:
            raise ValueError(f"Unknown Cypher operation: {operation}")

    # Raw Cypher implementations for complex operations
    async def _portfolio_analytics(self, property_id: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Portfolio overview with nested aggregations - COMPLEX"""
        base_query = """
        MATCH (p:Property)
        OPTIONAL MATCH (p)-[:HAS_UNIT]->(u:Unit)
        OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease {status: 'active'})
        """
        
        if property_id:
            base_query += " WHERE p.id = $property_id"
            
        query = base_query + """
        WITH p, COUNT(u) as total_units, COUNT(l) as occupied_units
        RETURN 
            COUNT(DISTINCT p) as total_properties,
            SUM(total_units) as total_units,
            SUM(occupied_units) as total_occupied_units,
            AVG(TOFLOAT(occupied_units) / total_units * 100) as avg_occupancy_rate,
            COLLECT({
                property_id: p.id,
                property_name: p.name,
                property_type: p.property_type,
                total_units: total_units,
                occupied_units: occupied_units,
                occupancy_rate: (TOFLOAT(occupied_units) / total_units * 100)
            }) as properties
        """
        
        parameters = {"property_id": property_id} if property_id else {}
        result = await self.neo4j_manager.execute_query(query, parameters)
        return result[0] if result else {}

    async def _find_staff_by_department_cypher(self, department_code: str, status: Optional[str] = None, limit: int = 50, **kwargs) -> List[StaffAgent]:
        """Staff by department with relationship traversal - COMPLEX"""
        query = """
        MATCH (s:StaffAgent)-[:BELONGS_TO]->(d:Department {code: $department_code})
        WHERE $status IS NULL OR s.status = $status
        RETURN s.ontology_id as ontology_id,
               s.staff_reference as staff_reference,
               s.personal_info as personal_info,
               s.status as status,
               s.authority_level as authority_level,
               s.last_active_at as last_active_at
        ORDER BY s.last_active_at DESC
        LIMIT $limit
        """
        
        result = await self.neo4j_manager.execute_query(query, {
            "department_code": department_code,
            "status": status,
            "limit": limit
        })
        
        return [StaffAgent(**record) for record in result]

    async def _tenant_satisfaction_analytics(self, property_id: str, **kwargs) -> List[Dict[str, Any]]:
        """Multi-hop tenant satisfaction analytics - ANALYTICAL"""
        query = """
        MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
        OPTIONAL MATCH (u)-[:CURRENT_LEASE]->(l:Lease)-[:LEASED_TO]->(t:Tenant)
        OPTIONAL MATCH (t)-[:SUBMITTED]->(mr:MaintenanceRequest)
        OPTIONAL MATCH (t)-[:HAS_REVIEW]->(r:Review)
        WITH p, u, l, t, mr, r
        RETURN 
            p.name as property_name,
            COUNT(DISTINCT t) as total_tenants,
            COUNT(DISTINCT r) as total_reviews,
            AVG(r.rating) as avg_review_rating,
            COUNT(DISTINCT mr) as total_maintenance_requests,
            SUM(CASE WHEN mr.priority = 'emergency' THEN 1 ELSE 0 END) as emergency_requests
        """
        
        return await self.neo4j_manager.execute_query(query, {"property_id": property_id})

    async def _temporal_maintenance_analysis(self, property_id: str, **kwargs) -> List[Dict[str, Any]]:
        """Temporal maintenance response analysis - ANALYTICAL"""
        query = """
        MATCH (p:Property {id: $property_id})-[:HAS_UNIT]->(u:Unit)
        MATCH (u)-[:HAS_MAINTENANCE]->(mr:MaintenanceRequest)
        WHERE mr.status = 'completed' AND mr.completed_at IS NOT NULL
        RETURN 
            AVG(duration.between(mr.completed_at, mr.created_at).hours) as avg_response_hours
        """
        
        return await self.neo4j_manager.execute_query(query, {"property_id": property_id})

    async def _add_skill_cypher(self, staff_id: str, skill_name: str, proficiency_level: str = "intermediate", **kwargs) -> bool:
        """Add skill with relationship management - MEDIUM"""
        query = """
        MATCH (s:StaffAgent {ontology_id: $staff_id})
        MERGE (sk:Skill {name: $skill_name})
        MERGE (s)-[r:HAS_SKILL]->(sk)
        SET r.proficiency_level = $proficiency_level, r.certified_at = datetime()
        RETURN s, sk
        """
        
        try:
            await self.neo4j_manager.execute_query(query, {
                "staff_id": staff_id,
                "skill_name": skill_name,
                "proficiency_level": proficiency_level
            })
            return True
        except Exception:
            return False

    async def _checkpoint_version_management(self, thread_id: str, checkpoint_id: str, **kwargs) -> bool:
        """Checkpoint version chain management - ANALYTICAL"""
        query = """
        MATCH (t:Thread {thread_id: $thread_id})
        MATCH (c:Checkpoint {id: $checkpoint_id})
        OPTIONAL MATCH (t)-[:HAS_CHECKPOINT]->(prev:Checkpoint)
        WHERE prev.id <> $checkpoint_id
        WITH c, prev ORDER BY prev.created_at DESC LIMIT 1
        WHERE prev IS NOT NULL
        CREATE (prev)-[:NEXT_VERSION]->(c)
        """
        
        try:
            await self.neo4j_manager.execute_query(query, {
                "thread_id": thread_id,
                "checkpoint_id": checkpoint_id
            })
            return True
        except Exception:
            return False

    async def _index_statistics(self, index_name: str = None, **kwargs) -> List[Dict[str, Any]]:
        """Index statistics with Neo4j procedures - ANALYTICAL"""
        if index_name:
            query = """
            CALL db.indexStats() YIELD indexName, totalRows, readOps, writeOps
            WHERE indexName = $index_name
            RETURN indexName, totalRows, readOps, writeOps
            """
            parameters = {"index_name": index_name}
        else:
            query = "CALL db.indexStats() YIELD indexName, totalRows, readOps, writeOps RETURN *"
            parameters = {}
            
        return await self.neo4j_manager.execute_query(query, parameters)

    # Performance and monitoring methods
    def get_query_statistics(self) -> Dict[str, Any]:
        """Get query execution statistics"""
        total = self.query_stats["total_queries"]
        if total == 0:
            return self.query_stats
            
        stats = self.query_stats.copy()
        stats["ogm_success_rate"] = (self.query_stats["ogm_queries"] - self.query_stats["ogm_failures"]) / max(self.query_stats["ogm_queries"], 1) * 100
        stats["cypher_usage_rate"] = self.query_stats["cypher_queries"] / total * 100
        stats["fallback_rate"] = self.query_stats["cypher_fallbacks"] / max(self.query_stats["ogm_failures"], 1) * 100
        
        return stats

    def reset_statistics(self):
        """Reset query statistics"""
        self.query_stats = {
            "ogm_queries": 0,
            "cypher_queries": 0,
            "ogm_failures": 0,
            "cypher_fallbacks": 0,
            "total_queries": 0
        }

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        health = {
            "service_status": "healthy",
            "ogm_available": self.ogm is not None,
            "neo4j_connected": False,
            "repositories_initialized": all([
                self.agent_repo is not None,
                self.staff_agent_repo is not None,
                self.group_repo is not None
            ]),
            "query_stats": self.get_query_statistics()
        }
        
        try:
            # Test database connection
            await self.neo4j_manager.execute_query("RETURN 1")
            health["neo4j_connected"] = True
        except Exception as e:
            health["service_status"] = "degraded"
            health["error"] = str(e)
            
        return health


# Global hybrid service instance
hybrid_graph_service = HybridGraphService()


# Convenience functions for common operations
async def get_agent(agent_id: str) -> Optional[Agent]:
    """Get agent by ID using optimal routing"""
    return await hybrid_graph_service.execute_query("find_by_id", entity_id=agent_id)

async def find_ready_agents(group: Optional[str] = None, limit: int = 5) -> List[Agent]:
    """Find ready agents using optimal routing"""
    return await hybrid_graph_service.execute_query("find_ready_agents", group=group, limit=limit)

async def get_portfolio_analytics(property_id: Optional[str] = None) -> Dict[str, Any]:
    """Get portfolio analytics using raw Cypher"""
    return await hybrid_graph_service.execute_query("portfolio_analytics", property_id=property_id)

async def find_staff_by_department(department_code: str, status: Optional[str] = None) -> List[StaffAgent]:
    """Find staff by department with relationship traversal"""
    return await hybrid_graph_service.execute_query("find_staff_by_department", department_code=department_code, status=status)