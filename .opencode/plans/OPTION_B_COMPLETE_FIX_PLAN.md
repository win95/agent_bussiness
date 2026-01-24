# Option B - Complete Fix Implementation Plan
# Hotel AI Knowledge Graph Import Migration

## Overview

This document provides a comprehensive strategy for fixing all 49 knowledge graph import issues in the Hotel AI application systematically.

**Scope**: 49 files across 8 layers  
**Estimated Time**: 12-16 hours total  
**Risk Level**: Medium (systematic approach)  
**Success Rate**: High with proper testing  

---

## 1. All Affected Files by Category

### Core Layer (5 files)
- ai-pms-app/app/core/graphiti_manager.py
- ai-pms-app/app/core/graphiti_cache.py
- ai-pms-app/app/core/graphiti_index_manager.py
- ai-pms-app/app/core/graphiti_monitoring.py
- ai-pms-app/app/core/graphiti_search_recipes.py

### Knowledge Layer (2 files)
- ai-pms-app/app/knowledge/graphiti_service_manager.py
- ai-pms-app/app/shared/graphiti_manager.py

### Analytics Layer (8 files)
- ai-pms-app/app/analytics/analytics_engine.py
- ai-pms-app/app/analytics/modular_analytics_engine.py
- ai-pms-app/app/analytics/ml_models.py
- ai-pms-app/app/analytics/data/sources/knowledge_graph_source.py
- ai-pms-app/app/analytics/data/unified_manager.py
- ai-pms-app/app/analytics/data/__init__.py

### Application Layer (6 files)
- ai-pms-app/app/application/analytics/analytics_engine.py
- ai-pms-app/app/application/analytics/modular_analytics_engine.py
- ai-pms-app/app/application/analytics/ml_models.py
- ai-pms-app/app/application/analytics/data/sources/knowledge_graph_source.py
- ai-pms-app/app/application/analytics/data/unified_manager.py
- ai-pms-app/app/application/analytics/data/__init__.py

### Presentation Layer (3 files)
- ai-pms-app/app/presentation/routes/analytics.py
- ai-pms-app/app/presentation/routes/knowledge_graph.py
- ai-pms-app/app/presentation/routes/graphiti_admin.py

### Infrastructure Layer (2 files)
- ai-pms-app/app/infrastructure/business_tools/graphiti_tool.py
- ai-pms-app/app/shared/extractors/erp_extractor.py
- ai-pms-app/app/shared/extractors/conversation_extractor.py

### Workflow Layer (3 files)
- ai-pms-app/app/application/workflows/knowledge_graph_workflow.py
- ai-pms-app/app/application/workflows/dynamic/graph_enhanced.py

### Domain Services Layer (2 files)
- ai-pms-app/app/domain/services/predictive_analytics.py
- ai-pms-app/app/domain/services/temporal_analytics.py

### Testing & Validation Files (15+ files)
- validate_graphiti_setup.py
- run_graphiti_tests.py
- tests/test_graphiti_integration.py
- tests/test_analytics.py
- run_analytics_tests.py
- Various test and validation scripts

---

## 2. Dependency Hierarchy

### Level 1 - Foundation (Must fix first)
1. app/shared/graphiti_manager.py - Core singleton manager
2. app/core/graphiti_manager.py - Primary implementation
3. app/knowledge/graphiti_service_manager.py - Service layer

### Level 2 - Core Services (Depend on Level 1)
4. app/core/graphiti_cache.py
5. app/core/graphiti_index_manager.py
6. app/core/graphiti_monitoring.py
7. app/core/graphiti_search_recipes.py

### Level 3 - Data Sources (Depend on Level 2)
8. app/analytics/data/sources/knowledge_graph_source.py
9. app/application/analytics/data/sources/knowledge_graph_source.py

### Level 4 - Analytics Engines (Depend on Level 3)
10. app/analytics/analytics_engine.py
11. app/analytics/modular_analytics_engine.py
12. app/analytics/ml_models.py
13. app/application/analytics/analytics_engine.py
14. app/application/analytics/modular_analytics_engine.py
15. app/application/analytics/ml_models.py

### Level 5 - Presentation & Routes (Depend on Level 4)
16. app/presentation/routes/analytics.py
17. app/presentation/routes/knowledge_graph.py
18. app/presentation/routes/graphiti_admin.py

### Level 6 - Business Logic (Depend on Level 5)
19. app/infrastructure/business_tools/graphiti_tool.py
20. app/shared/extractors/erp_extractor.py
21. app/shared/extractors/conversation_extractor.py

### Level 7 - Workflows & Services (Depend on Level 6)
22. app/application/workflows/knowledge_graph_workflow.py
23. app/application/workflows/dynamic/graph_enhanced.py
24. app/domain/services/predictive_analytics.py
25. app/domain/services/temporal_analytics.py

---

## 3. Exact Import Transformations Needed

### Pattern A: knowledge_graph imports → shared imports
```python
# BEFORE
from ..knowledge_graph.graphiti_manager import GraphitiManager
from ..knowledge_graph.graphiti_client import GraphitiConfig
from ..knowledge_graph.graphiti_cache import GraphitiCacheManager

# AFTER
from ...shared.graphiti_manager import GraphitiManager
# GraphitiConfig usage removed - replaced with direct GraphitiManager methods
# GraphitiCacheManager usage removed - integrated into GraphitiManager
```

### Pattern B: knowledge_graph.graphiti_client imports → shared.graphiti_manager
```python
# BEFORE
from app.knowledge_graph.graphiti_client import GraphitiClient, GraphitiConfig

# AFTER
from app.shared.graphiti_manager import GraphitiManager
```

### Pattern C: app.core.graphiti_manager imports → shared.graphiti_manager
```python
# BEFORE
from app.core.graphiti_manager import graphiti_manager

# AFTER
from app.shared.graphiti_manager import graphiti_manager
```

### Pattern D: knowledge_graph imports → service_manager
```python
# BEFORE
from app.knowledge.graphiti_manager import graphiti_manager

# AFTER
from app.knowledge.graphiti_service_manager import graphiti_service_manager
```

---

## 4. GraphitiConfig to GraphitiManager Migration

### Files that need GraphitiConfig removal:

#### 1. analytics/data/sources/knowledge_graph_source.py
```python
# BEFORE
from ...knowledge_graph.graphiti_client import GraphitiConfig
def __init__(self):
    self.graphiti_config = GraphitiConfig(**self.config)

# AFTER
from ....shared.graphiti_manager import GraphitiManager
def __init__(self):
    self.graphiti_manager = GraphitiManager()
```

#### 2. analytics/modular_analytics_engine.py
```python
# BEFORE
from ..knowledge_graph.graphiti_client import GraphitiConfig
def __init__(self, config: GraphitiConfig = None):
    self.config = config or GraphitiConfig()

# AFTER
from ...shared.graphiti_manager import GraphitiManager
def __init__(self, graphiti_manager: GraphitiManager = None):
    self.graphiti_manager = graphiti_manager or GraphitiManager()
```

#### 3. presentation/routes/analytics.py
```python
# BEFORE
from ...knowledge_graph.graphiti_client import GraphitiConfig
config = GraphitiConfig()

# AFTER
from ....shared.graphiti_manager import GraphitiManager
graphiti_manager = GraphitiManager()
```

---

## 5. 8-Phase Implementation Strategy

### Phase 1: Foundation Layer (1-2 hours)
**Critical Priority - Core System**

Files to Fix:
1. app/shared/graphiti_manager.py - Core singleton
2. app/core/graphiti_manager.py - Main implementation  
3. app/knowledge/graphiti_service_manager.py - Service layer

Key Changes:
- Fix core import paths
- Establish GraphitiManager as central singleton
- Remove GraphitiConfig dependencies

Success Criteria:
- GraphitiManager initializes correctly
- Core imports resolve
- No circular dependencies

### Phase 2: Core Services (2-3 hours)
**Infrastructure Foundation**

Files to Fix:
4. app/core/graphiti_cache.py
5. app/core/graphiti_index_manager.py 
6. app/core/graphiti_monitoring.py
7. app/core/graphiti_search_recipes.py

Key Changes:
- Update imports to use shared GraphitiManager
- Remove duplicate cache management
- Standardize service interfaces

Success Criteria:
- All core services import correctly
- Cache management functional
- Monitoring system working

### Phase 3: Data Sources (2 hours)
**Data Pipeline Core**

Files to Fix:
8. app/analytics/data/sources/knowledge_graph_source.py
9. app/application/analytics/data/sources/knowledge_graph_source.py
10. app/analytics/data/__init__.py
11. app/application/analytics/data/__init__.py

Key Changes:
- Replace GraphitiConfig with GraphitiManager
- Fix import paths from knowledge_graph to shared
- Update initialization patterns

Success Criteria:
- Data sources connect to GraphitiManager
- Import paths resolve correctly
- Data pipeline functional

### Phase 4: Analytics Engines (3-4 hours)
**Business Logic Core**

Files to Fix:
12-17. All analytics engine and ML model files

Key Changes:
- Replace GraphitiConfig usage patterns
- Update import paths throughout analytics
- Standardize GraphitiManager usage

Success Criteria:
- Analytics engines initialize correctly
- ML models can access knowledge graph
- Business logic preserved

### Phase 5: Presentation Layer (2 hours)
**API Endpoints**

Files to Fix:
18-20. Route files for analytics, knowledge graph, graphiti admin

Key Changes:
- Update route import paths
- Fix endpoint initialization
- Ensure proper dependency injection

Success Criteria:
- API endpoints load correctly
- Knowledge graph routes work
- Admin panel functional

### Phase 6: Business Logic (2-3 hours)
**Operations Core**

Files to Fix:
21-26. Business tools and extractors

Key Changes:
- Update business tool imports
- Fix extractor integration
- Ensure ERP integration works

Success Criteria:
- Business tools operational
- ERP extractors working
- Integration preserved

### Phase 7: Workflows & Services (2 hours)
**Process Automation**

Files to Fix:
27-31. Workflow and domain service files

Key Changes:
- Update workflow imports
- Fix domain service dependencies
- Ensure process automation works

Success Criteria:
- Workflows execute correctly
- Domain services functional
- Automation preserved

### Phase 8: Testing & Validation (3-4 hours)
**Quality Assurance**

Files to Fix:
32-49. Test and validation files

Key Changes:
- Update all test file imports
- Fix validation scripts
- Ensure test coverage maintained

Success Criteria:
- All tests pass
- Validation scripts work
- Test coverage preserved

---

## 6. Risk Management Strategy

### High-Risk Files (Extra Attention)
1. app/shared/graphiti_manager.py - Core singleton
2. app/analytics/data/sources/knowledge_graph_source.py - Data pipeline
3. app/presentation/routes/knowledge_graph.py - API endpoints

### Mitigation Approach
- Backup Before Each Phase
- Test After Each File
- Rollback Ready
- Feature Flags For Gradual Rollout

---

## 7. Implementation Checklist

### Pre-Implementation
- [ ] Full codebase backup
- [ ] Feature branch created
- [ ] Baseline tests documented
- [ ] Environment prepared

### During Implementation
- [ ] Each file tested individually
- [ ] Phase integration tests pass
- [ ] Performance benchmarks monitored
- [ ] Error handling verified

### Post-Implementation
- [ ] Full test suite passes
- [ ] All API endpoints functional
- [ ] Performance benchmarks met
- [ ] Documentation updated

---

## 8. Success Metrics

### Technical Success
- ✅ All 49 import issues resolved
- ✅ All tests passing
- ✅ Zero regression in functionality
- ✅ Performance maintained

### Business Success
- ✅ Staff management system operational
- ✅ Analytics engine functional
- ✅ Knowledge graph integration working
- ✅ All hotel departments supported

---

## 9. Quick Reference Commands

### Environment Setup
```bash
cd ai-pms-app
pip install -r requirements.txt
```

### Testing Commands
```bash
# Test after each phase
python -m pytest tests/unit/
python -m pytest tests/integration/
python -m pytest tests/e2e/

# Specific tests
python validate_graphiti_setup.py
python run_graphiti_tests.py
```

### Application Testing
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 10. Common Issues & Solutions

### Import Path Issues
- Always check relative import depth (../ vs ../../)
- Verify file exists at target location
- Check for circular dependencies

### GraphitiManager Issues
- Ensure singleton pattern is maintained
- Verify async initialization where needed
- Check configuration settings

### Testing Issues
- Update test imports with main application
- Ensure mock objects match new interfaces
- Verify test data compatibility

---

## Summary

This comprehensive plan provides:
- Systematic approach to fixing all import issues
- Risk mitigation through phased implementation
- Quality assurance with testing at each step
- Business continuity by maintaining core functionality

Total timeline: 12-16 hours for complete system restoration

The plan ensures minimal disruption while systematically addressing all 49 knowledge graph import issues across the Hotel AI application.