# hotel-ai-app/README.md
# Hotel AI System with Graphiti Knowledge Graph Integration

## 🎯 Overview

Hotel AI system now includes advanced Graphiti knowledge graph capabilities for enhanced relationship (edges) searching, semantic understanding, and temporal analysis. This integration provides your AI agents with institutional memory, pattern recognition, and contextually-aware decision making.

## 📋 Key Features

### 🧠 Graphiti Integration
- **Neo4j Graph Database**: Persistent knowledge storage
- **Hybrid Search**: Semantic + keyword + graph traversal
- **Temporal Reasoning**: Time-based relationship analysis
- **Entity Management**: Hotel entities (Guests, Bookings, Rooms, Staff, Services)
- **Relationship Intelligence**: Complex relationship patterns and strength analysis

### 🔍 Search Capabilities

#### **Multi-Strategy Search**
```python
# Available search configurations
from graphiti_core.search.search_config_recipes import (
    # Semantic search with MMR reranking
    COMBINED_HYBRID_SEARCH_MMR,
    NODE_HYBRID_SEARCH_RRF,
    
    # Hybrid search with cross-encoder
    COMBINED_HYBRID_SEARCH_MMR,
    EDGE_HYBRID_SEARCH_CROSS_ENCODER,
    
    # Keyword search
    BM25_KEYWORD_SEARCH,
    
    # Graph traversal
    EDGE_HYBRID_SEARCH_RRF,
    COMMUNITY_HYBRID_SEARCH_RRF,
    NODE_DISTANCE,
    
    # Episode-based search
    EDGE_HYBRID_SEARCH_EPISODE_MENTIONS
    NODE_HYBRID_SEARCH_MMR,
    EDGE_HYBRID_SEARCH_NODE_DISTANCE
)
```

#### **Advanced Search Examples**
```python
# Hybrid search with hotel-specific entities
search_config = COMBINED_HYBRID_SEARCH_MMR.model_copy()
results = await graphiti_manager.graphiti.search(
    query="Guest luxury room preferences",
    config=search_config
)

# Temporal relationship analysis
from graphiti_core.search.search_config_recipes import (
    EDGE_HYBRID_SEARCH_EPISODE_MENTIONS
)
query_config = EDGE_HYBRID_SEARCH_EPISODE_MENTIONS.model_copy()
results = await graphiti_manager.graphiti.search(
    query="Guest complete journey analysis",
    config=search_config
)
```

### 🏗️ API Endpoints

#### **Knowledge Graph Search**
```
POST /knowledge-graph/search
{
    "query": "Available rooms with air conditioning",
    "search_type": "hybrid",
    "limit": 10
}
```

#### **Relationship Analysis**
```
POST /knowledge-graph/relationships
{
    "entity_id": "guest-123",
    "relationship_types": ["BOOKED_BY", "STAYED_IN"],
    "depth": 3
}
```

#### **Entity-Specific Queries**
```
GET /knowledge-graph/relationships/{entity_id}
```

### 🔄 Workflow Integration

#### **Knowledge-Enhanced Workflows**
```python
# Enhanced request processing
from app.workflows.knowledge_graph_workflow import enhance_request_with_knowledge

# Automatic enhancement before task execution
enhanced_state = await enhance_request_with_knowledge(state)

# Knowledge graph search tool
from app.workflows.knowledge_graph_workflow import knowledge_graph_search_tool
search_results = await knowledge_graph_search_tool({
    "search_query": "Guest preferences for next stay"
})

# Relationship-aware agent assignment
staff_assignment = await enhanced_assign_agent_with_knowledge(state)
```

### 📊 Data Models

#### **Hotel Entities**
```python
# Guest entity
{
    "name": "John Doe",
    "email": "john@example.com",
    "room_preference": "king_bed, air_conditioned",
    "loyalty_status": "gold"
}

# Booking entity  
{
    "booking_id": "BKG-2024-001",
    "guest_id": "guest-123",
    "status": "confirmed",
    "total_amount": 599.99
}

# Staff entity
{
    "name": "Alice Smith",
    "role": "concierge",
    "department": "front_office",
    "skills": ["multilingual", "vip_service", "conflict_resolution"]
}
```

## 🚀 Quick Start

### **1. Installation**
```bash
# Install dependencies
pip install graphiti-core[neo4j] graphiti-core[openai]

# Set environment variables
export GRAPHITI_API_KEY=your-openai-key
export NEO4J_URI=bolt://localhost:7687
export NEO4J_USERNAME=neo4j
export NEO4J_PASSWORD=your-password
```

### **2. Test Connection**
```python
from app.core.graphiti_manager import GraphitiManager

# Test initialization
manager = GraphitiManager(
    neo4j_uri="bolt://localhost:7687",
    openai_api_key="your-api-key"
)

# Test search
results = await manager.search_guest_relationships("John Doe")
```

### **3. Basic Search**
```python
# Semantic search
from graphiti_core.search.search_config_recipes import NODE_HYBRID_SEARCH_RRF

config = NODE_HYBRID_SEARCH_RRF.model_copy()
results = await graphiti.search("Available rooms", config=config)

# Relationship search
from graphiti_core.search.search_config_recipes import EDGE_HYBRID_SEARCH_RRF

config = EDGE_HYBRID_SEARCH_RRF.model_copy()
results = await graphiti.search("guest-123", config=config)
```

## 🔧 Advanced Usage

### **Temporal Analysis**
```python
# Analyze guest journey patterns
from app.services.temporal_analytics import TemporalAnalytics

analysis = await temporal_analytics.analyze_guest_journey("guest-123", days=30)
```

### **Predictive Analytics**
```python
# Predict room demand
from app.services.predictive_analytics import PredictiveAnalytics

prediction = await predictive_analytics.predict_room_demand("hilton", "premium_suite", 7)
```

## 📈 API Response Examples

### **Search Results**
```json
{
  "status": "success",
  "query": "luxury rooms",
  "total_found": 8,
  "results": [
    {
      "type": "entity",
      "uuid": "room-123",
      "name": "Presidential Suite 301",
      "properties": {
        "room_type": "suite",
        "capacity": 4,
        "amenities": ["jacuzzi", "minibar", "ocean_view"]
      }
    }
  ]
}
```

### **Relationship Analysis**
```json
{
  "status": "success", 
  "entity_id": "guest-123",
  "relationships": [
    {
      "uuid": "rel-456",
      "type": "BOOKED_BY",
      "source_uuid": "room-123",
      "target_uuid": "guest-123",
      "confidence": 0.95,
      "source_name": "Presidential Suite 301",
      "target_name": "John Doe"
    }
  ]
}
```

## 🎯 Benefits

### **🧠 Enhanced Decision Making**
- **Complete Guest Profile**: Full history and preferences
- **Relationship Intelligence**: Understand guest-staff connections
- **Pattern Recognition**: Identify trends and behaviors
- **Personalization**: Tailored recommendations

### **📈 Operational Intelligence**
- **Booking Pattern Analysis**: Optimize occupancy
- **Staff Performance**: Monitor effectiveness
- **Service Demand Forecasting**: Predictive analytics
- **Revenue Enhancement**: Upsell opportunities

### **🤖 AI Agent Enhancement**
- **Contextual Understanding**: Rich background for interactions
- **Relationship-Aware Responses**: Consider existing relationships
- **Temporal Reasoning**: Time-based pattern changes
- **Predictive Assistance**: Suggest actions based on history

---

**Your Hotel AI system now has powerful Graphiti-powered knowledge graph capabilities!** 🚀

## 🔧 Installation Steps

1. **Add Dependencies**: Update requirements.txt with Graphiti
2. **Configure Environment**: Set API keys and database connections
3. **Initialize Graphiti**: Setup knowledge graph with hotel entities
4. **Test Integration**: Verify search and relationship functionality
5. **Deploy**: Use in production workflows

Ready to implement? Let me know which component you'd like to start with!