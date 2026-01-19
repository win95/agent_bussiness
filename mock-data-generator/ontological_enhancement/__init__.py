"""
Ontological Enhancement Module Entry Point
Advanced reasoning and semantic enhancement for Hotel AI systems
"""

from .ontology_enhancement_integration import OntologyEnhancementManager, OntologyEnhancementConfig
from .reasoner_interface import ReasoningStrategy

# Convenience functions for easy access
_ontology_manager = None

def get_ontology_manager() -> OntologyEnhancementManager:
    """Get the global ontology enhancement manager instance"""
    global _ontology_manager
    if _ontology_manager is None:
        _ontology_manager = OntologyEnhancementManager()
    return _ontology_manager

async def initialize_ontology_enhancement(config: OntologyEnhancementConfig = None,
                                     graphiti_manager=None, 
                                     neo4j_manager=None) -> bool:
    """Initialize ontology enhancement with existing systems"""
    manager = get_ontology_manager()
    return await manager.initialize(config, graphiti_manager, neo4j_manager)

async def perform_semantic_inference(query: dict) -> list:
    """Perform semantic inference over enhanced entities"""
    manager = get_ontology_manager()
    return await manager.perform_semantic_inference(query)

async def get_enhanced_entities(entity_type: str = None, limit: int = 100) -> list:
    """Get enhanced semantic entities"""
    manager = get_ontology_manager()
    return await manager.get_semantic_entities(entity_type, limit)

async def get_inference_history(limit: int = 50) -> list:
    """Get inference history"""
    manager = get_ontology_manager()
    return await manager.get_inference_history(limit)

async def get_enhancement_metrics() -> dict:
    """Get enhancement performance metrics"""
    manager = get_ontology_manager()
    return await manager.get_enhancement_metrics()

async def cleanup_ontology_enhancement():
    """Cleanup ontology enhancement resources"""
    manager = get_ontology_manager()
    await manager.cleanup()

# Export main classes
__all__ = [
    'OntologyEnhancementManager',
    'OntologyEnhancementConfig', 
    'SemanticEntity',
    'InferenceTrace',
    'get_ontology_manager',
    'initialize_ontology_enhancement',
    'perform_semantic_inference',
    'get_enhanced_entities',
    'get_inference_history',
    'get_enhancement_metrics',
    'cleanup_ontology_enhancement'
]