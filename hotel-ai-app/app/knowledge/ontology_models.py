# app/knowledge/ontology_models.py
"""
Ontology Update Data Structures for Real-Time Feature Ontology Updates

Defines data models for incremental ontology updates, feature extraction,
and semantic enhancement with validation and consistency checking.
"""

import logging
from typing import List, Dict, Optional, Any, Union, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import uuid
import json

logger = logging.getLogger(__name__)

class UpdateType(Enum):
    """Type of ontology update"""
    CREATE_ENTITY = "create_entity"
    UPDATE_ENTITY = "update_entity"
    DELETE_ENTITY = "delete_entity"
    CREATE_RELATIONSHIP = "create_relationship"
    UPDATE_RELATIONSHIP = "update_relationship"
    DELETE_RELATIONSHIP = "delete_relationship"
    CREATE_PROPERTY = "create_property"
    UPDATE_PROPERTY = "update_property"
    DELETE_PROPERTY = "delete_property"
    SCHEMA_CHANGE = "schema_change"

class EntityType(Enum):
    """Entity types in hotel ontology"""
    GUEST = "guest"
    ROOM = "room"
    STAFF = "staff"
    SERVICE = "service"
    RESERVATION = "reservation"
    FACILITY = "facility"
    AMENITY = "amenity"
    DEPARTMENT = "department"
    EQUIPMENT = "equipment"
    EVENT = "event"
    REVIEW = "review"
    PAYMENT = "payment"
    INVOICE = "invoice"

class RelationshipType(Enum):
    """Relationship types in hotel ontology"""
    BOOKED_BY = "BOOKED_BY"
    ASSIGNED_TO = "ASSIGNED_TO"
    OWNS = "OWNS"
    MANAGES = "MANAGES"
    MEMBER_OF = "MEMBER_OF"
    HAS_SKILL = "HAS_SKILL"
    PROVIDES_SERVICE = "PROVIDES_SERVICE"
    LOCATED_IN = "LOCATED_IN"
    PART_OF = "PART_OF"
    RELATED_TO = "RELATED_TO"
    REVIEWED_BY = "REVIEWED_BY"
    PAID_FOR = "PAID_FOR"
    ATTENDS = "ATTENDS"

class PropertyType(Enum):
    """Property types in ontology"""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATETIME = "datetime"
    DATE = "date"
    TIME = "time"
    LIST = "list"
    OBJECT = "object"

class UpdatePriority(Enum):
    """Priority levels for updates"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"

class ValidationStatus(Enum):
    """Validation status of ontology updates"""
    PENDING = "pending"
    VALIDATING = "validating"
    VALID = "valid"
    INVALID = "invalid"
    CONFLICT = "conflict"
    APPLIED = "applied"
    FAILED = "failed"

@dataclass
class OntologyProperty:
    """Property definition for ontology entities"""
    name: str
    property_type: PropertyType
    value: Any
    confidence: float = 1.0
    required: bool = False
    unique: bool = False
    indexed: bool = True
    temporal_constraints: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class OntologyEntity:
    """Entity in hotel ontology"""
    id: str
    entity_type: EntityType
    properties: Dict[str, OntologyProperty] = field(default_factory=dict)
    relationships: Dict[str, List[str]] = field(default_factory=dict)
    confidence: float = 1.0
    temporal_validity: Dict[str, datetime] = field(default_factory=dict)
    provenance: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class OntologyRelationship:
    """Relationship between entities"""
    id: str
    relationship_type: RelationshipType
    source_entity_id: str
    target_entity_id: str
    properties: Dict[str, OntologyProperty] = field(default_factory=dict)
    confidence: float = 1.0
    temporal_validity: Dict[str, datetime] = field(default_factory=dict)
    provenance: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class DiscoveredFeature:
    """Feature discovered from real-time data streams"""
    id: str
    name: str
    description: str
    feature_type: EntityType
    extraction_method: str
    confidence: float
    source_data: Dict[str, Any]
    temporal_context: Dict[str, Any] = field(default_factory=dict)
    related_entities: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    discovered_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class ValidationRule:
    """Validation rule for ontology updates"""
    id: str
    name: str
    description: str
    rule_type: str  # "schema", "consistency", "business_logic"
    condition: str  # Cypher or logical expression
    severity: str  # "error", "warning", "info"
    enabled: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class ValidationReport:
    """Validation report for ontology update"""
    update_id: str
    status: ValidationStatus
    errors: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[Dict[str, Any]] = field(default_factory=list)
    info: List[Dict[str, Any]] = field(default_factory=list)
    confidence_score: float = 1.0
    processing_time_ms: int = 0
    validated_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class SchemaChange:
    """Schema change definition"""
    id: str
    change_type: str  # "add_entity_type", "add_relationship_type", "add_property"
    target: str  # Entity or relationship type
    definition: Dict[str, Any]
    migration_script: Optional[str] = None
    rollback_script: Optional[str] = None
    validation_rules: List[ValidationRule] = field(default_factory=list)
    requires_approval: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class OntologyUpdate:
    """Complete ontology update with all components"""
    id: str
    update_type: UpdateType
    priority: UpdatePriority
    entities: List[OntologyEntity] = field(default_factory=list)
    relationships: List[OntologyRelationship] = field(default_factory=list)
    schema_changes: List[SchemaChange] = field(default_factory=list)
    discovered_features: List[DiscoveredFeature] = field(default_factory=list)
    validation_rules: List[ValidationRule] = field(default_factory=list)
    
    # Metadata
    source: str = "system"
    confidence: float = 1.0
    provenance: Dict[str, Any] = field(default_factory=dict)
    temporal_constraints: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)  # Update dependencies
    
    # Status tracking
    status: ValidationStatus = ValidationStatus.PENDING
    validation_report: Optional[ValidationReport] = None
    applied_at: Optional[datetime] = None
    rollback_available: bool = True
    checkpoint_id: Optional[str] = None
    
    # Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    scheduled_for: Optional[datetime] = None
    
    def __post_init__(self):
        """Generate ID if not provided"""
        if not self.id:
            self.id = str(uuid.uuid4())
    
    @property
    def cypher_query(self) -> str:
        """Generate Cypher query for this update"""
        queries = []
        
        # Entity operations
        for entity in self.entities:
            if self.update_type == UpdateType.CREATE_ENTITY:
                query = self._create_entity_query(entity)
            elif self.update_type == UpdateType.UPDATE_ENTITY:
                query = self._update_entity_query(entity)
            elif self.update_type == UpdateType.DELETE_ENTITY:
                query = self._delete_entity_query(entity)
            else:
                continue
            queries.append(query)
        
        # Relationship operations
        for relationship in self.relationships:
            if self.update_type == UpdateType.CREATE_RELATIONSHIP:
                query = self._create_relationship_query(relationship)
            elif self.update_type == UpdateType.UPDATE_RELATIONSHIP:
                query = self._update_relationship_query(relationship)
            elif self.update_type == UpdateType.DELETE_RELATIONSHIP:
                query = self._delete_relationship_query(relationship)
            else:
                continue
            queries.append(query)
        
        return "; ".join(queries)
    
    @property
    def parameters(self) -> Dict[str, Any]:
        """Generate parameters for Cypher query"""
        params = {
            "update_id": self.id,
            "timestamp": datetime.utcnow().isoformat(),
            "source": self.source,
            "confidence": self.confidence
        }
        
        # Entity parameters
        for i, entity in enumerate(self.entities):
            entity_key = f"entity_{i}"
            params[entity_key] = {
                "id": entity.id,
                "type": entity.entity_type.value,
                "properties": {
                    name: {
                        "value": prop.value,
                        "type": prop.property_type.value,
                        "confidence": prop.confidence
                    }
                    for name, prop in entity.properties.items()
                },
                "confidence": entity.confidence,
                "provenance": entity.provenance
            }
        
        # Relationship parameters
        for i, relationship in enumerate(self.relationships):
            rel_key = f"relationship_{i}"
            params[rel_key] = {
                "id": relationship.id,
                "type": relationship.relationship_type.value,
                "source": relationship.source_entity_id,
                "target": relationship.target_entity_id,
                "properties": {
                    name: {
                        "value": prop.value,
                        "type": prop.property_type.value,
                        "confidence": prop.confidence
                    }
                    for name, prop in relationship.properties.items()
                },
                "confidence": relationship.confidence,
                "provenance": relationship.provenance
            }
        
        return params
    
    def _create_entity_query(self, entity: OntologyEntity) -> str:
        """Generate CREATE entity query"""
        props_str = ", ".join([
            f"{name}: $entity_{i}.properties.{name}.value"
            for i, entity in enumerate(self.entities)
            for name in entity.properties.keys()
        ])
        return f"CREATE (e:{entity.entity_type.value} {{{props_str}}) SET e.id = $entity_{i}.id, e.confidence = $entity_{i}.confidence, e.provenance = $entity_{i}.provenance"
    
    def _update_entity_query(self, entity: OntologyEntity) -> str:
        """Generate UPDATE entity query"""
        set_clauses = []
        for name, prop in entity.properties.items():
            set_clauses.append(f"e.{name} = $entity_{i}.properties.{name}.value")
        
        return f"MATCH (e {{id: $entity_{i}.id}}) SET {', '.join(set_clauses)}, e.updated_at = $timestamp, e.confidence = $entity_{i}.confidence"
    
    def _delete_entity_query(self, entity: OntologyEntity) -> str:
        """Generate DELETE entity query"""
        return f"MATCH (e {{id: $entity_{i}.id}}) DETACH DELETE e"
    
    def _create_relationship_query(self, relationship: OntologyRelationship) -> str:
        """Generate CREATE relationship query"""
        props_str = ", ".join([
            f"{name}: $relationship_{i}.properties.{name}.value"
            for i, rel in enumerate(self.relationships)
            for name in rel.properties.keys()
        ])
        return f"MATCH (a), (b) WHERE a.id = $relationship_{i}.source AND b.id = $relationship_{i}.target CREATE (a)-[r:{relationship.relationship_type.value} {{{props_str}}}]->(b)"
    
    def _update_relationship_query(self, relationship: OntologyRelationship) -> str:
        """Generate UPDATE relationship query"""
        set_clauses = []
        for name, prop in relationship.properties.items():
            set_clauses.append(f"r.{name} = $relationship_{i}.properties.{name}.value")
        
        return f"MATCH (a)-[r:{relationship.relationship_type.value}]->(b) WHERE a.id = $relationship_{i}.source AND b.id = $relationship_{i}.target SET {', '.join(set_clauses)}, r.updated_at = $timestamp"
    
    def _delete_relationship_query(self, relationship: OntologyRelationship) -> str:
        """Generate DELETE relationship query"""
        return f"MATCH (a)-[r:{relationship.relationship_type.value}]->(b) WHERE a.id = $relationship_{i}.source AND b.id = $relationship_{i}.target DELETE r"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            "id": self.id,
            "update_type": self.update_type.value,
            "priority": self.priority.value,
            "entities": [
                {
                    "id": e.id,
                    "entity_type": e.entity_type.value,
                    "properties": {
                        name: {
                            "name": prop.name,
                            "type": prop.property_type.value,
                            "value": prop.value,
                            "confidence": prop.confidence,
                            "required": prop.required,
                            "unique": prop.unique,
                            "indexed": prop.indexed
                        }
                        for name, prop in e.properties.items()
                    },
                    "relationships": e.relationships,
                    "confidence": e.confidence,
                    "provenance": e.provenance,
                    "created_at": e.created_at.isoformat(),
                    "updated_at": e.updated_at.isoformat()
                }
                for e in self.entities
            ],
            "relationships": [
                {
                    "id": r.id,
                    "relationship_type": r.relationship_type.value,
                    "source_entity_id": r.source_entity_id,
                    "target_entity_id": r.target_entity_id,
                    "properties": {
                        name: {
                            "name": prop.name,
                            "type": prop.property_type.value,
                            "value": prop.value,
                            "confidence": prop.confidence,
                            "required": prop.required,
                            "unique": prop.unique,
                            "indexed": prop.indexed
                        }
                        for name, prop in r.properties.items()
                    },
                    "confidence": r.confidence,
                    "provenance": r.provenance,
                    "created_at": r.created_at.isoformat(),
                    "updated_at": r.updated_at.isoformat()
                }
                for r in self.relationships
            ],
            "discovered_features": [
                {
                    "id": f.id,
                    "name": f.name,
                    "description": f.description,
                    "feature_type": f.feature_type.value,
                    "extraction_method": f.extraction_method,
                    "confidence": f.confidence,
                    "source_data": f.source_data,
                    "related_entities": f.related_entities,
                    "discovered_at": f.discovered_at.isoformat()
                }
                for f in self.discovered_features
            ],
            "schema_changes": [
                {
                    "id": sc.id,
                    "change_type": sc.change_type,
                    "target": sc.target,
                    "definition": sc.definition,
                    "requires_approval": sc.requires_approval,
                    "created_at": sc.created_at.isoformat()
                }
                for sc in self.schema_changes
            ],
            "source": self.source,
            "confidence": self.confidence,
            "provenance": self.provenance,
            "status": self.status.value,
            "validation_report": self.validation_report.to_dict() if self.validation_report else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "cypher_query": self.cypher_query,
            "parameters": self.parameters
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OntologyUpdate":
        """Create OntologyUpdate from dictionary"""
        # Implementation for deserialization
        update = cls(
            id=data["id"],
            update_type=UpdateType(data["update_type"]),
            priority=UpdatePriority(data["priority"]),
            source=data.get("source", "system"),
            confidence=data.get("confidence", 1.0),
            provenance=data.get("provenance", {})
        )
        
        # Parse entities
        for entity_data in data.get("entities", []):
            entity = OntologyEntity(
                id=entity_data["id"],
                entity_type=EntityType(entity_data["entity_type"]),
                confidence=entity_data.get("confidence", 1.0),
                provenance=entity_data.get("provenance", {}),
                created_at=datetime.fromisoformat(entity_data["created_at"]),
                updated_at=datetime.fromisoformat(entity_data["updated_at"])
            )
            update.entities.append(entity)
        
        # Parse relationships
        for rel_data in data.get("relationships", []):
            relationship = OntologyRelationship(
                id=rel_data["id"],
                relationship_type=RelationshipType(rel_data["relationship_type"]),
                source_entity_id=rel_data["source_entity_id"],
                target_entity_id=rel_data["target_entity_id"],
                confidence=rel_data.get("confidence", 1.0),
                provenance=rel_data.get("provenance", {}),
                created_at=datetime.fromisoformat(rel_data["created_at"]),
                updated_at=datetime.fromisoformat(rel_data["updated_at"])
            )
            update.relationships.append(relationship)
        
        return update