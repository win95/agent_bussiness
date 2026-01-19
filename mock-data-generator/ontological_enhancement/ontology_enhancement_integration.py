"""
Ontology Enhancement Integration
Connects the advanced reasoning engine with existing Neo4j/Graphiti knowledge layer
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import uuid

from .complete_reasoning_engine import CompleteReasoningEngine, ReasoningEngineConfig
from .langsmith_integration import get_langsmith_integration
from ..hotel_ai_app.app.knowledge.graphiti_client import GraphitiManager
from ..hotel_ai_app.app.knowledge.neo4j_manager import StaffNeo4jManager

logger = logging.getLogger(__name__)

@dataclass
class OntologyEnhancementConfig:
    """Configuration for ontology enhancement"""
    enable_reasoning_engine: bool = True
    enable_semantic_reasoning: bool = True
    enable_temporal_reasoning: bool = True
    enable_learning: bool = False
    reasoning_strategies: List[str] = field(default_factory=lambda: ["rule_based", "probabilistic"])
    enable_conflict_resolution: bool = True
    integrate_with_graphiti: bool = True
    integrate_with_neo4j: bool = True

@dataclass
class SemanticEntity:
    """Enhanced semantic entity with reasoning capabilities"""
    id: str
    type: str
    properties: Dict[str, Any] = field(default_factory=dict)
    relationships: List[Dict[str, Any]] = field(default_factory=list)
    confidence: float = 1.0
    reasoning_proof: Optional[str] = None
    temporal_constraints: Dict[str, Any] = field(default_factory=dict)
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class InferenceTrace:
    """Complete trace of reasoning process"""
    inference_id: str
    entity_id: str
    reasoning_strategies: List[str]
    processing_time_ms: int
    confidence: float
    conclusions: List[Dict[str, Any]]
    conflicts_detected: List[Dict[str, Any]] = field(default_factory=list)
    conflicts_resolved: List[Dict[str, Any]] = field(default_factory=list)
    explanation: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class OntologyEnhancementManager:
    """Manages ontology enhancement with advanced reasoning capabilities"""
    
    def __init__(self, config: OntologyEnhancementConfig = None):
        self.config = config or OntologyEnhancementConfig()
        self.reasoning_engine = CompleteReasoningEngine()
        self.graphiti_manager = None
        self.neo4j_manager = None
        self.langsmith_integration = get_langsmith_integration()
        
        # Enhanced semantic entities
        self.semantic_entities: Dict[str, SemanticEntity] = {}
        self.inference_history: List[InferenceTrace] = []
        
        # Performance tracking
        self.enhancement_metrics = {
            "total_inferences": 0,
            "successful_inferences": 0,
            "average_confidence": 1.0,
            "average_processing_time_ms": 0.0,
            "conflicts_detected": 0,
            "conflicts_resolved": 0,
            "reasoning_strategy_usage": {},
            "semantic_enhancements": 0
        }
        
        logger.info("OntologyEnhancementManager initialized")
    
    async def initialize(self, graphiti_manager: GraphitiManager = None,
                       neo4j_manager: StaffNeo4jManager = None) -> bool:
        """Initialize ontology enhancement with existing knowledge layers"""
        try:
            # Store references to existing systems
            self.graphiti_manager = graphiti_manager
            self.neo4j_manager = neo4j_manager
            
            # Initialize reasoning engine
            reasoning_config = ReasoningEngineConfig(
                max_strategies=3,
                default_conflict_resolution="use_best_confidence",
                enable_langsmith_tracing=self.config.enable_reasoning_engine and self.langsmith_integration is not None,
                enable_learning=self.config.enable_learning
            )
            
            success = await self.reasoning_engine.initialize(reasoning_config)
            if not success:
                logger.error("Failed to initialize reasoning engine")
                return False
            
            # Initialize semantic reasoning systems
            if self.config.enable_semantic_reasoning:
                await self._initialize_semantic_reasoning()
            
            if self.config.enable_temporal_reasoning:
                await self._initialize_temporal_reasoning()
            
            logger.info("OntologyEnhancementManager initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize OntologyEnhancementManager: {e}")
            return False
    
    async def _initialize_semantic_reasoning(self):
        """Initialize semantic reasoning capabilities"""
        # Map existing Neo4j entities to enhanced semantic entities
        if self.neo4j_manager:
            await self._enhance_neo4j_entities()
        
        # Map existing Graphiti entities to enhanced semantic entities
        if self.graphiti_manager:
            await self._enhance_graphiti_entities()
        
        logger.info("Semantic reasoning initialized")
    
    async def _initialize_temporal_reasoning(self):
        """Initialize temporal reasoning capabilities"""
        # Set up temporal constraints for hotel operations
        temporal_constraints = {
            "checkin_checkout_times": {"min_hours": 14, "max_hours": 16},
            "room_preparation_time": {"min_minutes": 30, "max_minutes": 120},
            "staff_shift_duration": {"min_hours": 4, "max_hours": 12},
            "emergency_response_time": {"max_minutes": 2},
            "maintenance_window": {"allowed_hours": [2, 3, 4]}
        }
        
        # Store temporal constraints in reasoning engine
        for constraint_name, constraint_values in temporal_constraints.items():
            await self.reasoning_engine.add_fact(
                Fact(
                    id=f"temporal_constraint_{constraint_name}",
                    predicate="has_constraint",
                    subject="hotel",
                    object=constraint_values
                )
            )
        
        logger.info("Temporal reasoning initialized")
    
    async def enhance_entity_with_reasoning(self, entity_type: str, entity_id: str,
                                        properties: Dict[str, Any]) -> SemanticEntity:
        """Enhance an entity with reasoning capabilities"""
        semantic_entity = SemanticEntity(
            id=entity_id,
            type=entity_type,
            properties=properties,
            confidence=1.0
        )
        
        # Apply semantic reasoning to infer additional properties
        if entity_type == "guest":
            await self._enhance_guest_entity(semantic_entity)
        elif entity_type == "room":
            await self._enhance_room_entity(semantic_entity)
        elif entity_type == "staff":
            await self._enhance_staff_entity(semantic_entity)
        
        return semantic_entity
    
    async def _enhance_guest_entity(self, entity: SemanticEntity):
        """Enhance guest entity with semantic reasoning"""
        # Infer guest satisfaction based on properties
        if "total_spent" in entity.properties and "stay_duration" in entity.properties:
            satisfaction_score = min(1.0, (entity.properties.get("loyalty_tier", 1) * 0.3 + 
                               (1.0 / entity.properties.get("stay_duration", 1)) * 0.4))
            entity.properties["inferred_satisfaction"] = satisfaction_score
            entity.reasoning_proof = f"Guest satisfaction inferred: {satisfaction_score:.2f} based on spending and stay duration"
        
        # Infer preferred services
        if "service_requests" in entity.properties:
            service_types = [req.get("type") for req in entity.properties["service_requests"]]
            if "room_service" in service_types:
                entity.properties["inferred_preference_room_service"] = True
                entity.reasoning_proof += " | Prefers room service detected"
        
        # Temporal reasoning for check-in patterns
        if "checkin_times" in entity.properties:
            checkin_patterns = entity.properties["checkin_times"]
            if len(checkin_patterns) > 1:
                # Calculate average check-in time
                avg_hour = sum(t.hour for t in checkin_patterns) / len(checkin_patterns)
                if 14 <= avg_hour <= 16:
                    entity.properties["inferred_checkin_preference"] = "afternoon"
                    entity.reasoning_proof += f" | Prefers afternoon check-in (avg: {avg_hour}:00)"
        
        entity.last_updated = datetime.now().isoformat()
    
    async def _enhance_room_entity(self, entity: SemanticEntity):
        """Enhance room entity with semantic reasoning"""
        # Infer room optimal usage patterns
        if "occupancy_rate" in entity.properties:
            occupancy = entity.properties["occupancy_rate"]
            if occupancy > 0.8:
                entity.properties["inferred_optimal_pricing"] = "premium"
                entity.reasoning_proof += f" | High occupancy ({occupancy:.1%}) suggests premium pricing"
            elif occupancy < 0.5:
                entity.properties["inferred_optimal_pricing"] = "economy"
                entity.reasoning_proof += f" | Low occupancy ({occupancy:.1%}) suggests economy pricing"
        
        # Temporal reasoning for maintenance needs
        if "last_maintenance" in entity.properties:
            last_maintenance = datetime.fromisoformat(entity.properties["last_maintenance"])
            days_since_maintenance = (datetime.now() - last_maintenance).days
            if days_since_maintenance > 90:
                entity.properties["inferred_maintenance_urgent"] = True
                entity.reasoning_proof += f" | Maintenance needed ({days_since_maintenance} days ago)"
        
        entity.last_updated = datetime.now().isoformat()
    
    async def _enhance_staff_entity(self, entity: SemanticEntity):
        """Enhance staff entity with semantic reasoning"""
        # Infer staff performance based on task completion
        if "task_completion_rate" in entity.properties and "tasks_assigned" in entity.properties:
            completion_rate = entity.properties["task_completion_rate"]
            tasks_assigned = entity.properties["tasks_assigned"]
            
            if completion_rate > 0.9 and tasks_assigned > 5:
                entity.properties["inferred_performance_level"] = "excellent"
                entity.reasoning_proof += f" | Excellent performance: {completion_rate:.1%} completion rate"
            elif completion_rate > 0.7:
                entity.properties["inferred_performance_level"] = "good"
                entity.reasoning_proof += f" | Good performance: {completion_rate:.1%} completion rate"
            elif completion_rate < 0.5:
                entity.properties["inferred_performance_level"] = "needs_improvement"
                entity.reasoning_proof += f" | Needs improvement: {completion_rate:.1%} completion rate"
        
        # Infer skill level from experience and certifications
        if "experience_years" in entity.properties and "certifications" in entity.properties:
            experience = entity.properties["experience_years"]
            certifications = entity.properties["certifications"]
            
            inferred_skill_level = min(5, int(experience / 2) + len(certifications))
            entity.properties["inferred_skill_level"] = inferred_skill_level
            entity.reasoning_proof += f" | Skill level inferred: {inferred_skill_level} based on {experience} years, {len(certifications)} certifications"
        
        entity.last_updated = datetime.now().isoformat()
    
    async def _enhance_neo4j_entities(self):
        """Enhance Neo4j entities with semantic reasoning"""
        if not self.neo4j_manager:
            return
        
        # Get existing staff entities
        staff_entities = await self.neo4j_manager.get_all_staff()
        
        for staff in staff_entities:
            enhanced_entity = await self.enhance_entity_with_reasoning(
                "staff",
                staff.get("id"),
                staff.get("properties", {})
            )
            
            self.semantic_entities[enhanced_entity.id] = enhanced_entity
        
        logger.info(f"Enhanced {len(staff_entities)} Neo4j staff entities with semantic reasoning")
    
    async def _enhance_graphiti_entities(self):
        """Enhance Graphiti entities with semantic reasoning"""
        if not self.graphiti_manager:
            return
        
        # Get existing guest entities
        guest_entities = await self.graphiti_manager.get_guests(limit=50)
        
        for guest in guest_entities:
            enhanced_entity = await self.enhance_entity_with_reasoning(
                "guest",
                guest.get("id"),
                guest.get("properties", {})
            )
            
            self.semantic_entities[enhanced_entity.id] = enhanced_entity
        
        logger.info(f"Enhanced {len(guest_entities)} Graphiti guest entities with semantic reasoning")
    
    async def perform_semantic_inference(self, query: Dict[str, Any]) -> List[SemanticEntity]:
        """Perform semantic inference over enhanced entities"""
        inference_start = datetime.now()
        inference_id = str(uuid.uuid4())
        
        try:
            # Convert query to reasoning goals
            goals = self._query_to_goals(query)
            
            # Create facts from current semantic entities
            facts = []
            for entity in self.semantic_entities.values():
                for prop_name, prop_value in entity.properties.items():
                    facts.append(Fact(
                        id=f"{entity.id}_{prop_name}",
                        predicate=prop_name,
                        subject=entity.id,
                        object=prop_value,
                        confidence=entity.confidence,
                        source="semantic_enhancement"
                    ))
            
            results = []
            total_processing_time = 0
            
            # Perform reasoning for each goal
            for goal in goals:
                goal_start = datetime.now()
                
                # Use reasoning engine for inference
                reasoning_result = await self.reasoning_engine.infer(
                    goal=goal,
                    facts=facts,
                    strategies=self.config.reasoning_strategies
                )
                
                # Convert reasoning results to semantic entities
                for conclusion in reasoning_result.conclusions:
                    if reasoning_result.success:
                        # Create enhanced semantic entity from conclusion
                        enhanced_entity = await self._create_entity_from_conclusion(conclusion, goal)
                        if enhanced_entity:
                            results.append(enhanced_entity)
                
                goal_time = (datetime.now() - goal_start).total_seconds() * 1000
                total_processing_time += goal_time
            
            # Create inference trace
            trace = InferenceTrace(
                inference_id=inference_id,
                entity_id="semantic_inference",
                reasoning_strategies=self.config.reasoning_strategies,
                processing_time_ms=total_processing_time,
                confidence=reasoning_result.confidence if reasoning_result.success else 0.0,
                conclusions=[{
                    "id": e.id,
                    "type": e.type,
                    "properties": e.properties
                } for e in results],
                conflicts_detected=reasoning_result.conflicts_detected if reasoning_result.success else [],
                conflicts_resolved=reasoning_result.conflicts_resolved if reasoning_result.success else [],
                explanation=reasoning_result.explanation
            )
            
            self.inference_history.append(trace)
            self._update_enhancement_metrics(trace)
            
            # Trace to LangSmith
            if self.langsmith_integration:
                await self.langsmith_integration.create_virtualization_trace(
                    "semantic_inference",
                    {
                        "query": query,
                        "goals_count": len(goals),
                        "facts_count": len(facts),
                        "results_count": len(results),
                        "reasoning_strategies": self.config.reasoning_strategies
                    }
                )
            
            logger.info(f"Semantic inference {inference_id} completed in {total_processing_time}ms")
            return results
            
        except Exception as e:
            logger.error(f"Semantic inference failed: {e}")
            return []
    
    async def _create_entity_from_conclusion(self, conclusion: Fact, goal: Dict[str, Any]) -> Optional[SemanticEntity]:
        """Create semantic entity from reasoning conclusion"""
        try:
            # Map conclusion to semantic entity type
            if goal.target_predicate == "optimal_guest_experience":
                return SemanticEntity(
                    id=f"inferred_{goal.id}",
                    type="guest",
                    properties={
                        "optimal_service": conclusion.object,
                        "reasoning_confidence": conclusion.confidence,
                        "inference_source": "reasoning_engine"
                    },
                    confidence=conclusion.confidence,
                    reasoning_proof=f"Optimal service inferred: {conclusion.object} with confidence {conclusion.confidence}"
                )
            
            elif goal.target_predicate == "room_optimization":
                return SemanticEntity(
                    id=f"room_optimization_{goal.id}",
                    type="room",
                    properties={
                        "optimal_allocation": conclusion.object,
                        "reasoning_confidence": conclusion.confidence,
                        "inference_source": "reasoning_engine"
                    },
                    confidence=conclusion.confidence,
                    reasoning_proof=f"Room optimization inferred: {conclusion.object} with confidence {conclusion.confidence}"
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to create entity from conclusion: {e}")
            return None
    
    def _query_to_goals(self, query: Dict[str, Any]) -> List:
        """Convert user query to reasoning goals"""
        goals = []
        
        # Example query to goals mapping
        if "optimize_guest_experience" in query.get("intent", ""):
            goals.append({
                "id": str(uuid.uuid4()),
                "description": "Optimize guest experience based on preferences",
                "target_predicate": "optimal_guest_experience",
                "target_conditions": {
                    "maximize_satisfaction": True,
                    "minimize_wait_time": True,
                    "utilize_preferences": True
                }
            })
        
        if "optimize_room_allocation" in query.get("intent", ""):
            goals.append({
                "id": str(uuid.uuid4()),
                "description": "Optimize room allocation for maximum revenue",
                "target_predicate": "room_optimization",
                "target_conditions": {
                    "maximize_revenue": True,
                    "maximize_occupancy": True,
                    "satisfaction_threshold": query.get("satisfaction_threshold", 0.8)
                }
            })
        
        if "predict_staff_performance" in query.get("intent", ""):
            goals.append({
                "id": str(uuid.uuid4()),
                "description": "Predict staff performance based on patterns",
                "target_predicate": "performance_prediction",
                "target_conditions": {
                    "accuracy_threshold": query.get("accuracy_threshold", 0.8),
                    "factors": ["experience", "workload", "certifications"]
                }
            })
        
        return goals
    
    def _update_enhancement_metrics(self, trace: InferenceTrace):
        """Update enhancement performance metrics"""
        self.enhancement_metrics["total_inferences"] += 1
        if trace.confidence > 0.5:
            self.enhancement_metrics["successful_inferences"] += 1
        
        # Update averages
        total = self.enhancement_metrics["total_inferences"]
        successful = self.enhancement_metrics["successful_inferences"]
        self.enhancement_metrics["average_confidence"] = (
            (self.enhancement_metrics["average_confidence"] * (total - 1) + trace.confidence) / total
        )
        self.enhancement_metrics["average_processing_time_ms"] = (
            (self.enhancement_metrics["average_processing_time_ms"] * (total - 1) + trace.processing_time_ms) / total
        )
        
        self.enhancement_metrics["conflicts_detected"] += len(trace.conflicts_detected)
        self.enhancement_metrics["conflicts_resolved"] += len(trace.conflicts_resolved)
        
        # Update strategy usage
        for strategy in trace.reasoning_strategies:
            if strategy not in self.enhancement_metrics["reasoning_strategy_usage"]:
                self.enhancement_metrics["reasoning_strategy_usage"][strategy] = 0
            self.enhancement_metrics["reasoning_strategy_usage"][strategy] += 1
        
        # Update semantic enhancements count
        self.enhancement_metrics["semantic_enhancements"] = len(self.semantic_entities)
    
    async def get_enhancement_metrics(self) -> Dict[str, Any]:
        """Get comprehensive enhancement metrics"""
        return self.enhancement_metrics.copy()
    
    async def get_semantic_entities(self, entity_type: str = None, limit: int = 100) -> List[SemanticEntity]:
        """Get enhanced semantic entities"""
        entities = list(self.semantic_entities.values())
        
        if entity_type:
            entities = [e for e in entities if e.type == entity_type]
        
        return entities[:limit] if limit > 0 else entities
    
    async def get_inference_history(self, limit: int = 50) -> List[InferenceTrace]:
        """Get inference history"""
        return self.inference_history[-limit:] if limit > 0 else self.inference_history
    
    async def cleanup(self):
        """Cleanup ontology enhancement resources"""
        logger.info("Cleaning up OntologyEnhancementManager")
        
        await self.reasoning_engine.cleanup()
        self.semantic_entities.clear()
        self.inference_history.clear()
        self.enhancement_metrics.clear()
        
        logger.info("OntologyEnhancementManager cleanup completed")