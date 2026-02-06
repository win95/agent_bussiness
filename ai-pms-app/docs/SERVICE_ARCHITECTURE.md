# AI-PMS-App Service Architecture Specification

## Overview
This document details the service architecture for the Advanced Reservation Management Tool, including service layers, design patterns, and integration points.

---

## 1. Architecture Overview

### 1.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Presentation Layer                       │
│  (API Endpoints, Web UI, Mobile Apps, Third-party Clients)  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                     Application Layer                        │
│         (Agents, Workflows, Tool Registry, Tasks)           │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                      Business Layer                          │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐│
│  │   Group      │ │   Inventory  │ │  Advanced Reservation││
│  │ Reservation  │ │   Control    │ │     Management       ││
│  │   Service    │ │   Service    │ │        Tool          ││
│  └──────────────┘ └──────────────┘ └──────────────────────┘│
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐│
│  │ Reservation  │ │   Pricing    │ │     Analytics        ││
│  │   Service    │ │   Service    │ │       Service        ││
│  └──────────────┘ └──────────────┘ └──────────────────────┘│
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                      Domain Layer                            │
│         (Models, Repositories, Domain Logic)                 │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                  Infrastructure Layer                        │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐│
│  │ ERP Adapter  │ │   Database   │ │   Message Queue      ││
│  │(Tryton/ERP   │ │   (Neo4j,    │ │   (RabbitMQ/Redis)   ││
│  │   Next)      │ │    SQLite)   │ │                      ││
│  └──────────────┘ └──────────────┘ └──────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Service Layer Design

### 2.1 Base Service Architecture

All business services inherit from `BaseBusinessService`:

```python
class BaseBusinessService(ABC):
    """Base class for all business services"""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = logging.getLogger(service_name)
        self.erp_adapter = self._get_erp_adapter()
    
    @abstractmethod
    def get_service_config(self) -> Dict[str, Any]:
        """Return service configuration"""
        pass
    
    @abstractmethod
    def validate_business_rules(self, operation: str, data: Dict) -> bool:
        """Validate business rules for operation"""
        pass
```

**Key Principles**:
- **Single Responsibility**: Each service has one clear purpose
- **Dependency Injection**: Services receive dependencies through constructors
- **Interface Segregation**: Services expose minimal required interfaces
- **Asynchronous Operations**: All I/O operations use async/await patterns

---

### 2.2 Service Registry Pattern

**Location**: `services/service_registry.py`

**Purpose**: Central factory for service instantiation with lazy loading

```python
class ServiceRegistry:
    """Central registry for all business services"""
    
    _instances = {}
    
    @classmethod
    def get_group_reservation_service(cls) -> GroupReservationService:
        """Get or create group reservation service instance"""
        if 'group_reservation' not in cls._instances:
            cls._instances['group_reservation'] = GroupReservationService()
        return cls._instances['group_reservation']
    
    @classmethod
    def get_inventory_service(cls) -> InventoryControlService:
        """Get or create inventory control service instance"""
        if 'inventory_control' not in cls._instances:
            cls._instances['inventory_control'] = InventoryControlService()
        return cls._instances['inventory_control']
```

**Benefits**:
- Lazy initialization (services created only when needed)
- Singleton pattern for service instances
- Centralized dependency management
- Easy testing and mocking

---

## 3. Core Services

### 3.1 Group Reservation Service

**File**: `services/reservations/group_reservation_service.py`

**Responsibilities**:
- Create and manage business blocks
- Handle rooming list creation and management
- Track block amendments with audit trail
- Generate block analytics and performance metrics
- Integrate with inventory and reservation services

**Key Components**:

```python
class GroupReservationService(BaseBusinessService):
    """
    Advanced group reservation management service
    
    Features:
    - Business block lifecycle management
    - Rooming list automation
    - Block analytics and insights
    - Amendment tracking
    - Integration with inventory control
    """
    
    # Core Operations
    async def create_business_block(self, request: BlockRequest) -> Dict
    async def modify_block(self, block_id: str, amendment: BlockAmendment) -> Dict
    async def create_rooming_list(self, block_id: str, entries: List) -> Dict
    async def release_block(self, block_id: str, force: bool = False) -> Dict
    
    # Analytics
    async def get_block_summary(self, block_id: str) -> Dict
    async def get_block_analytics(self, filters: Optional[Dict]) -> Dict
```

**Integration Points**:
- **Inventory Service**: Check availability for block creation
- **Reservation Service**: Create individual reservations from rooming lists
- **ERP Adapter**: Persist block data and retrieve business rules
- **Analytics Service**: Generate performance metrics

---

### 3.2 Inventory Control Service

**File**: `services/inventory/inventory_control_service.py`

**Responsibilities**:
- Real-time inventory availability tracking
- Overbooking strategy management
- Channel inventory synchronization
- Yield management and optimization
- Inventory analytics and bottleneck detection

**Key Components**:

```python
class InventoryControlService(BaseBusinessService):
    """
    Advanced inventory control and yield management
    
    Features:
    - Real-time availability with caching
    - Multiple overbooking strategies
    - Channel synchronization
    - Inventory analytics
    - Yield optimization
    """
    
    # Availability Management
    async def check_block_availability(
        self, room_type: str, checkin: str, 
        checkout: str, room_count: int
    ) -> Dict
    
    # Control Configuration
    async def update_inventory_control(
        self, room_type: str, updates: Dict
    ) -> Dict
    
    async def set_overbooking_control(
        self, room_type: str, config: OverbookingConfig
    ) -> Dict
    
    # Analytics & Sync
    async def get_inventory_analytics(self, filters: Dict) -> Dict
    async def sync_inventory_channels(self, room_type: Optional[str]) -> Dict
```

**Caching Strategy**:
- **Cache Duration**: 5 minutes for inventory data
- **Cache Key**: `{room_type}:{date_range}`
- **Invalidation**: On inventory updates, reservations, or block changes

**Overbooking Strategies**:
1. **Percentage**: Fixed percentage over total rooms
2. **Fixed**: Fixed number of extra rooms
3. **Historical**: Based on historical no-show rates
4. **Seasonal**: Adjusted for seasonal patterns
5. **Dynamic**: AI-driven based on demand forecasting

---

### 3.3 Advanced Reservation Management Tool

**File**: `tools/advanced_reservation_management_tool.py`

**Responsibilities**:
- Intelligent room assignment with preference matching
- Advanced availability search with alternatives
- Predictive analytics for cancellations and revenue
- Dynamic pricing integration
- Performance monitoring and KPI tracking

**Key Components**:

```python
class AdvancedReservationManagementTool(BaseTool):
    """
    Intelligent reservation management with AI-powered features
    
    Features:
    - Preference-based room assignment
    - Intelligent upgrade detection
    - Predictive analytics
    - Dynamic pricing
    - Performance insights
    """
    
    # Required Tool Methods (13 total)
    async def check_advanced_availability(self, params: Dict) -> Dict
    async def assign_intelligent_room(self, params: Dict) -> Dict
    async def get_reservation_insights(self, reservation_id: str) -> Dict
    async def optimize_inventory(self, strategy: str) -> Dict
```

**Tool Registry Integration**:
- Implements `BaseTool` interface
- Validates input parameters
- Provides error handling with fallbacks
- Lazy service initialization

---

## 4. Data Models

### 4.1 Group Reservation Models

```python
@dataclass
class BlockRequest:
    """Business block creation request"""
    block_name: str
    group_name: str
    contact_person: str
    contact_email: str
    contact_phone: str
    block_type: BlockType
    room_type: str
    room_count: int
    checkin_date: str
    checkout_date: str
    rate_per_room: float
    currency: str = "USD"
    # ... additional fields

@dataclass
class RoomingListEntry:
    """Individual guest entry in rooming list"""
    block_id: str
    guest_name: str
    guest_email: str
    guest_phone: str
    room_type: str
    adults: int = 2
    children: int = 0
    # ... additional fields

@dataclass
class BlockAmendment:
    """Block modification request"""
    block_id: str
    amendment_type: str  # room_count, dates, rates, status
    amendment_data: Dict[str, Any]
    reason: str
    requested_by: str
```

### 4.2 Inventory Models

```python
@dataclass
class InventoryControl:
    """Inventory control configuration"""
    room_type: str
    total_rooms: int
    available_rooms: int
    occupied_rooms: int
    blocked_rooms: int
    maintenance_rooms: int
    overbooking_limit: int
    overbooking_strategy: OverbookingStrategy
    minimum_sellable: int
    stop_sell_threshold: int
    channel_allocation: Dict[str, int]

@dataclass
class OverbookingConfig:
    """Overbooking configuration settings"""
    strategy: OverbookingStrategy
    percentage_limit: float = 10.0
    fixed_limit: int = 2
    no_show_rate: float = 5.0
    seasonal_adjustments: Dict[str, float] = None
    enable_dynamic: bool = True
    forecast_days: int = 30
```

---

## 5. Workflow Integration

### 5.1 LangGraph Workflow Architecture

**Location**: `workflows/`

**Workflow Types**:
1. **Dynamic Workflows**: AI-driven, adaptive workflows
2. **Reservation Workflows**: Reservation lifecycle management
3. **Housekeeping Workflows**: Operational task management

**Task Template System**:
- **File**: `workflows/workflow_tasks.yaml`
- **Format**: YAML-based task definitions
- **Validation**: Schema validation on task creation

**Example Task Definition**:
```yaml
create_business_block:
  description: "Create a business block for group reservations"
  service: "group_reservation"
  method: "create_business_block"
  parameters:
    - name: "block_request"
      type: "BlockRequest"
      required: true
  validation:
    - check_inventory_availability
    - validate_contact_information
  post_actions:
    - sync_inventory_channels
    - send_confirmation_email
```

---

## 6. Integration Layer

### 6.1 ERP Adapter Pattern

**Purpose**: Abstract ERP system differences (Tryton vs ERPNext)

```python
class ERPAdapter(ABC):
    """Abstract ERP system adapter"""
    
    @abstractmethod
    async def create_record(self, model: str, data: Dict) -> str:
        """Create a record in ERP system"""
        pass
    
    @abstractmethod
    async def update_record(self, model: str, record_id: str, data: Dict) -> bool:
        """Update a record in ERP system"""
        pass
    
    @abstractmethod
    async def search_records(self, model: str, filters: List) -> List[Dict]:
        """Search records in ERP system"""
        pass
```

**Implementations**:
- `TrytonAdapter`: Tryton ERP integration
- `ERPNextAdapter`: ERPNext integration

---

### 6.2 Channel Integration

**Supported Channels**:
- **OTA**: Online Travel Agencies (Booking.com, Expedia)
- **GDS**: Global Distribution Systems (Amadeus, Sabre)
- **Direct**: Direct hotel booking
- **Corporate**: Corporate booking tools

**Synchronization Strategy**:
- **Real-time**: Push updates on inventory changes
- **Batch**: Scheduled sync every 15 minutes
- **Conflict Resolution**: Last-write-wins with audit logging

---

## 7. Performance Optimization

### 7.1 Caching Strategy

**Cache Layers**:
1. **Service Layer**: 5-minute cache for inventory data
2. **Database Layer**: Query result caching
3. **API Layer**: Response caching for read-heavy endpoints

**Cache Invalidation**:
- Time-based expiration (TTL)
- Event-driven invalidation on data changes
- Manual invalidation through admin interface

---

### 7.2 Asynchronous Processing

**Async Patterns**:
- All I/O operations use `async/await`
- Connection pooling for database connections
- Batch operations for bulk updates
- Background tasks for long-running operations

**Benefits**:
- Sub-second response times
- Horizontal scalability
- Efficient resource utilization
- Better concurrency handling

---

## 8. Error Handling & Logging

### 8.1 Error Handling Strategy

**Principles**:
- Fail gracefully with meaningful error messages
- Provide fallback mechanisms where possible
- Log all errors with context for debugging
- Return structured error responses

**Error Categories**:
1. **Validation Errors**: Invalid input data
2. **Business Rule Violations**: Failed business logic checks
3. **Integration Errors**: External system failures
4. **System Errors**: Internal failures

---

### 8.2 Logging Architecture

**Log Levels**:
- `DEBUG`: Detailed diagnostic information
- `INFO`: General informational messages
- `WARNING`: Warning messages for potential issues
- `ERROR`: Error messages for failures
- `CRITICAL`: Critical system failures

**Log Structure**:
```json
{
  "timestamp": "ISO-8601",
  "level": "INFO",
  "service": "group_reservation",
  "operation": "create_business_block",
  "user_id": "user_123",
  "trace_id": "trace_456",
  "message": "Block created successfully",
  "context": {}
}
```

---

## 9. Security Considerations

### 9.1 Authentication & Authorization

- **Authentication**: JWT tokens with OpenID Connect
- **Authorization**: Role-based access control (RBAC)
- **API Security**: API key authentication for service-to-service calls

### 9.2 Data Protection

- **Encryption at Rest**: Database encryption
- **Encryption in Transit**: TLS 1.3 for all API calls
- **PII Protection**: Sensitive data masking in logs
- **Audit Trail**: Complete audit logging for compliance

---

## 10. Scalability & Deployment

### 10.1 Horizontal Scaling

**Stateless Services**: All services are stateless for easy scaling
**Load Balancing**: Round-robin with health checks
**Database Sharding**: Partition by hotel property ID
**Cache Distribution**: Redis cluster for distributed caching

### 10.2 Deployment Architecture

**Containerization**: Docker containers for all services
**Orchestration**: Kubernetes for container orchestration
**CI/CD**: Automated testing and deployment pipelines
**Monitoring**: Prometheus + Grafana for metrics and alerting

---

*Last Updated: 2026-02-06*
