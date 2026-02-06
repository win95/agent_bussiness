# AI-PMS-App Data Models Specification

## Overview
This document defines all data models, enumerations, and data structures used throughout the Advanced Reservation Management Tool.

---

## 1. Group Reservation Domain Models

### 1.1 BlockRequest

**Purpose**: Request model for creating a new business block

**Structure**:
```python
@dataclass
class BlockRequest:
    """Business block creation request"""
    
    # Block Identification
    block_name: str                    # Unique block name
    group_name: str                    # Group/organization name
    
    # Contact Information
    contact_person: str                # Primary contact name
    contact_email: str                 # Contact email address
    contact_phone: str                 # Contact phone number
    
    # Block Configuration
    block_type: BlockType              # Type of business block
    room_type: str                     # Requested room type
    room_count: int                    # Number of rooms needed
    
    # Dates
    checkin_date: str                  # Check-in date (YYYY-MM-DD)
    checkout_date: str                 # Check-out date (YYYY-MM-DD)
    cut_off_date: Optional[str]        # Reservation cut-off date
    
    # Financial Terms
    rate_per_room: float               # Room rate per night
    currency: str = "USD"              # Currency code (ISO 4217)
    commission_rate: float = 0.0       # Commission percentage (0-100)
    payment_terms: str = "direct_bill" # Payment terms
    
    # Block Policies
    guaranteed_rooms: int = 0          # Number of guaranteed rooms
    release_back_days: int = 30        # Days before checkin to release
    special_instructions: Optional[str] # Special requests/notes
```

**Validation Rules**:
- `block_name`: Required, unique, max 200 characters
- `room_count`: Must be > 0
- `checkin_date` < `checkout_date`
- `cut_off_date` < `checkin_date`
- `commission_rate`: 0.0 to 100.0
- `guaranteed_rooms` <= `room_count`

---

### 1.2 RoomingListEntry

**Purpose**: Individual guest entry in a rooming list

**Structure**:
```python
@dataclass
class RoomingListEntry:
    """Individual guest entry in rooming list"""
    
    # Block Reference
    block_id: str                      # Parent block ID
    
    # Guest Information
    guest_name: str                    # Full guest name
    guest_email: str                   # Guest email address
    guest_phone: str                   # Guest phone number
    
    # Room Details
    room_type: str                     # Requested room type
    adults: int = 2                    # Number of adult guests
    children: int = 0                  # Number of children
    
    # Preferences & Requirements
    special_requests: Optional[str]    # Special requests
    dietary_requirements: Optional[str] # Dietary needs
    accessibility_needs: Optional[str] # Accessibility requirements
    
    # Timing
    arrival_time: Optional[str]        # Expected arrival (HH:MM)
    departure_time: Optional[str]      # Expected departure (HH:MM)
    
    # Assignment (populated after room assignment)
    room_number: Optional[str]         # Assigned room number
    room_rate: float = 0.0             # Assigned room rate
```

**Validation Rules**:
- `guest_name`: Required, max 200 characters
- `guest_email`: Valid email format
- `adults`: Must be >= 1
- `children`: Must be >= 0
- `arrival_time`, `departure_time`: Format HH:MM (24-hour)

---

### 1.3 BlockAmendment

**Purpose**: Request to modify an existing business block

**Structure**:
```python
@dataclass
class BlockAmendment:
    """Block modification request"""
    
    block_id: str                      # Block to modify
    amendment_type: str                # Type of amendment
    amendment_data: Dict[str, Any]     # Amendment details
    reason: str                        # Reason for change
    requested_by: str                  # User requesting change
    request_date: Optional[str] = None # Date of request
```

**Amendment Types**:
- `room_count`: Modify number of rooms
- `dates`: Change check-in/check-out dates
- `rates`: Update room rates
- `status`: Change block status
- `details`: Update block details
- `contact`: Update contact information

**Amendment Data Examples**:

```python
# Room count amendment
{
    "amendment_type": "room_count",
    "amendment_data": {
        "previous_count": 50,
        "new_count": 65,
        "effective_date": "2026-03-15"
    }
}

# Date amendment
{
    "amendment_type": "dates",
    "amendment_data": {
        "previous_checkin": "2026-04-01",
        "new_checkin": "2026-04-05",
        "previous_checkout": "2026-04-05",
        "new_checkout": "2026-04-10"
    }
}
```

---

### 1.4 BlockStatus Enumeration

**Purpose**: Business block lifecycle status

```python
class BlockStatus(Enum):
    """Business block status enumeration"""
    
    DRAFT = "draft"           # Block created, not confirmed
    ACTIVE = "active"         # Block confirmed and active
    PARTIAL = "partial"       # Partially consumed block
    RELEASED = "released"     # Block released to inventory
    EXPIRED = "expired"       # Block passed cut-off date
    CANCELLED = "cancelled"   # Block cancelled
```

**Status Transitions**:
```
DRAFT → ACTIVE → PARTIAL → RELEASED
  ↓       ↓        ↓
CANCELLED  ↓        ↓
         EXPIRED  EXPIRED
```

---

### 1.5 BlockType Enumeration

**Purpose**: Classification of business blocks

```python
class BlockType(Enum):
    """Business block type enumeration"""
    
    CORPORATE = "corporate"       # Corporate booking
    TOUR_GROUP = "tour_group"     # Tour group
    CONFERENCE = "conference"     # Conference/event
    WEDDING = "wedding"           # Wedding party
    SPORTS_TEAM = "sports_team"   # Sports team
    GOVERNMENT = "government"     # Government booking
    OTHER = "other"               # Other group types
```

---

## 2. Inventory Control Models

### 2.1 InventoryControl

**Purpose**: Room inventory configuration and state

**Structure**:
```python
@dataclass
class InventoryControl:
    """Inventory control configuration for room type"""
    
    # Room Type Configuration
    room_type: str                     # Room type identifier
    total_rooms: int                   # Total rooms of this type
    
    # Current Inventory State
    available_rooms: int               # Currently available rooms
    occupied_rooms: int                # Currently occupied rooms
    blocked_rooms: int                 # Rooms in business blocks
    maintenance_rooms: int             # Rooms under maintenance
    
    # Control Settings
    overbooking_limit: int             # Maximum overbooking allowed
    overbooking_strategy: OverbookingStrategy # Active strategy
    minimum_sellable: int              # Minimum rooms to keep available
    stop_sell_threshold: int           # Threshold to stop selling
    
    # Channel Distribution
    channel_allocation: Dict[str, int] # Allocation by channel
    
    # Metadata
    last_updated: str                  # Last update timestamp
```

**Calculated Fields**:
```python
total_allocated = occupied_rooms + blocked_rooms + maintenance_rooms
calculated_available = total_rooms - total_allocated
effective_available = available_rooms + overbooking_limit
```

---

### 2.2 AvailabilityRequest

**Purpose**: Request for room availability check

**Structure**:
```python
@dataclass
class AvailabilityRequest:
    """Room availability search request"""
    
    # Required Parameters
    room_type: str                     # Requested room type
    checkin_date: str                  # Check-in date (YYYY-MM-DD)
    checkout_date: str                 # Check-out date (YYYY-MM-DD)
    
    # Optional Parameters
    occupancy: int = 2                 # Number of guests
    exclude_reservation_id: Optional[str] = None  # Exclude from count
    exclude_block_id: Optional[str] = None        # Exclude from count
    channel: Optional[str] = None      # Booking channel filter
```

---

### 2.3 AvailabilityResult

**Purpose**: Result of availability check

**Structure**:
```python
@dataclass
class AvailabilityResult:
    """Room availability search result"""
    
    # Primary Result
    available: bool                    # Is room type available?
    available_rooms: int               # Number of available rooms
    total_rooms: int                   # Total rooms of this type
    
    # Daily Breakdown
    daily_breakdown: Dict[str, Dict[str, int]]  # Per-day availability
    # Format: {
    #     "2026-04-01": {
    #         "available": 10,
    #         "occupied": 45,
    #         "blocked": 5,
    #         "total": 60
    #     }
    # }
    
    # Alternatives
    alternatives: List[Dict[str, Any]] # Alternative room types
    # Format: [{
    #     "room_type": "deluxe",
    #     "available": True,
    #     "available_rooms": 15,
    #     "is_upgrade": True,
    #     "price_difference": 50.0
    # }]
    
    # Pricing & Restrictions
    pricing_impact: Dict[str, float]   # Dynamic pricing adjustments
    restrictions: List[str]            # Applicable restrictions
    confidence_score: float            # Confidence in availability (0-1)
```

---

### 2.4 OverbookingConfig

**Purpose**: Overbooking strategy configuration

**Structure**:
```python
@dataclass
class OverbookingConfig:
    """Overbooking configuration settings"""
    
    strategy: OverbookingStrategy      # Selected strategy
    
    # Strategy-specific Parameters
    percentage_limit: float = 10.0     # Percentage over capacity
    fixed_limit: int = 2               # Fixed number of rooms
    no_show_rate: float = 5.0          # Historical no-show rate (%)
    
    # Advanced Configuration
    seasonal_adjustments: Dict[str, float] = None  # Season multipliers
    enable_dynamic: bool = True        # Enable AI-driven adjustments
    forecast_days: int = 30            # Days to forecast demand
```

**Seasonal Adjustments Example**:
```python
{
    "high_season": 1.5,      # 50% more overbooking
    "low_season": 0.5,       # 50% less overbooking
    "shoulder_season": 1.0   # Normal overbooking
}
```

---

### 2.5 InventoryStatus Enumeration

**Purpose**: Room operational status

```python
class InventoryStatus(Enum):
    """Room inventory status enumeration"""
    
    AVAILABLE = "available"       # Available for booking
    OCCUPIED = "occupied"         # Currently occupied
    RESERVED = "reserved"         # Reserved but not occupied
    BLOCKED = "blocked"           # Blocked for group
    OUT_OF_ORDER = "out_of_order" # Not operational
    MAINTENANCE = "maintenance"   # Under maintenance
    CLEANING = "cleaning"         # Being cleaned
    INSPECTION = "inspection"     # Under inspection
```

---

### 2.6 OverbookingStrategy Enumeration

**Purpose**: Overbooking calculation strategies

```python
class OverbookingStrategy(Enum):
    """Overbooking strategy enumeration"""
    
    PERCENTAGE = "percentage"     # Fixed % over capacity
    FIXED = "fixed"               # Fixed number of rooms
    HISTORICAL = "historical"     # Based on no-show history
    SEASONAL = "seasonal"         # Seasonal adjustments
    DYNAMIC = "dynamic"           # AI-driven dynamic
```

**Strategy Calculations**:

```python
# Percentage Strategy
overbooking_limit = total_rooms * (percentage_limit / 100)

# Fixed Strategy
overbooking_limit = fixed_limit

# Historical Strategy
overbooking_limit = total_rooms * (no_show_rate / 100)

# Seasonal Strategy
base_limit = total_rooms * (percentage_limit / 100)
overbooking_limit = base_limit * seasonal_multiplier

# Dynamic Strategy
overbooking_limit = calculate_dynamic_limit(
    demand_forecast,
    historical_patterns,
    current_occupancy
)
```

---

## 3. Reservation Models

### 3.1 RoomPreferences

**Purpose**: Guest room preferences for intelligent assignment

**Structure**:
```python
@dataclass
class RoomPreferences:
    """Guest room preferences"""
    
    # Location Preferences
    floor: Optional[int] = None        # Preferred floor number
    floor_range: Optional[Tuple[int, int]] = None  # Floor range
    
    # View Preferences
    view: Optional[str] = None         # ocean, city, garden, mountain
    
    # Accessibility
    accessibility: bool = False        # Accessibility requirements
    
    # Room Features
    preferred_features: List[str] = field(default_factory=list)
    # Examples: "balcony", "bathtub", "kitchenette"
    
    # Specific Rooms
    preferred_rooms: List[str] = field(default_factory=list)
    
    # Proximity
    near_room: Optional[str] = None    # Prefer near this room
    away_from: List[str] = field(default_factory=list)  # Avoid areas
```

---

### 3.2 RoomAssignment

**Purpose**: Result of intelligent room assignment

**Structure**:
```python
@dataclass
class RoomAssignment:
    """Intelligent room assignment result"""
    
    # Assignment Details
    reservation_id: str                # Reservation identifier
    assigned_room: str                 # Assigned room number
    room_type: str                     # Room type
    
    # Assignment Quality
    assignment_score: float            # Match score (0-100)
    upgrade_applied: bool              # Was an upgrade given?
    upgrade_value: float = 0.0         # Value of upgrade
    
    # Rationale
    preference_matches: List[str]      # Matched preferences
    # Examples: ["floor_match", "view_match", "accessibility"]
    
    # Predictions
    guest_satisfaction_prediction: float  # Predicted satisfaction (0-1)
    
    # Metadata
    assigned_at: str                   # Assignment timestamp
    assigned_by: str                   # User or system
```

---

### 3.3 ReservationInsights

**Purpose**: Advanced analytics for a reservation

**Structure**:
```python
@dataclass
class ReservationInsights:
    """Comprehensive reservation insights"""
    
    reservation_id: str
    
    # Performance Insights
    cancellation_risk: str             # low, medium, high
    revenue_impact: float              # Financial impact
    loyalty_score: float               # Guest loyalty (0-100)
    
    # Predictive Insights
    no_show_probability: float         # Probability (0-1)
    upsell_opportunities: List[Dict]   # Upsell suggestions
    optimal_pricing: float             # Recommended rate
    
    # Behavioral Insights
    booking_pattern: str               # Early, last-minute, etc.
    preference_profile: Dict[str, Any] # Guest preferences
    historical_behavior: Dict[str, Any] # Past behavior patterns
    
    # Recommendations
    recommendations: List[str]         # Action recommendations
```

---

## 4. Analytics Models

### 4.1 BlockAnalytics

**Purpose**: Comprehensive analytics for group blocks

**Structure**:
```python
@dataclass
class BlockAnalytics:
    """Block performance analytics"""
    
    # Summary Metrics
    total_blocks: int                  # Total blocks in period
    active_blocks: int                 # Currently active blocks
    total_revenue: float               # Total revenue generated
    total_room_nights: int             # Total room nights
    
    # Performance Metrics
    average_pickup_rate: float         # Average room pickup %
    conversion_rate: float             # Block to reservation %
    average_revenue_per_block: float   # Average revenue
    cancellation_rate: float           # Block cancellation %
    
    # Trends
    block_volume_by_type: Dict[str, int]  # Blocks by type
    revenue_by_month: Dict[str, float]    # Monthly revenue
    pickup_trends: List[Dict]          # Pickup rate trends
    
    # Top Performers
    top_groups: List[Dict]             # Highest revenue groups
    best_performing_types: List[str]   # Best block types
```

---

### 4.2 InventoryAnalytics

**Purpose**: Inventory performance and optimization analytics

**Structure**:
```python
@dataclass
class InventoryAnalytics:
    """Inventory analytics and insights"""
    
    room_type: Optional[str]           # Specific room type or all
    
    # Utilization Metrics
    average_occupancy_rate: float      # Overall occupancy %
    peak_occupancy_days: List[str]     # Days at peak
    low_occupancy_days: List[str]      # Days at low occupancy
    
    # Bottlenecks
    bottlenecks: List[Dict]            # Inventory constraints
    # Format: [{
    #     "room_type": "standard",
    #     "constraint_type": "high_demand",
    #     "impact": "revenue_loss",
    #     "severity": "high"
    # }]
    
    # Opportunities
    opportunities: List[Dict]          # Revenue opportunities
    # Format: [{
    #     "opportunity_type": "upsell",
    #     "room_type": "deluxe",
    #     "potential_revenue": 5000.0,
    #     "probability": 0.75,
    #     "recommendation": "Promote deluxe upgrades"
    # }]
    
    # Forecast
    demand_forecast: Dict[str, float]  # Forecasted demand by date
    revenue_forecast: Dict[str, float] # Forecasted revenue by date
```

---

## 5. Workflow Models

### 5.1 WorkflowTask

**Purpose**: Workflow task definition

**Structure**:
```python
@dataclass
class WorkflowTask:
    """Workflow task configuration"""
    
    # Task Identification
    task_id: str                       # Unique task identifier
    task_name: str                     # Human-readable name
    description: str                   # Task description
    
    # Service Integration
    service: str                       # Target service name
    method: str                        # Service method to call
    
    # Parameters
    parameters: List[Dict]             # Parameter definitions
    # Format: [{
    #     "name": "param_name",
    #     "type": "str",
    #     "required": True,
    #     "default": None
    # }]
    
    # Validation
    validation: List[str]              # Validation steps
    
    # Post-Actions
    post_actions: List[str]            # Actions after task completion
    
    # Metadata
    created_at: str
    updated_at: str
```

---

## 6. Channel Integration Models

### 6.1 ChannelAllocation

**Purpose**: Inventory allocation per distribution channel

**Structure**:
```python
@dataclass
class ChannelAllocation:
    """Channel-specific inventory allocation"""
    
    room_type: str                     # Room type
    channel: str                       # Channel identifier
    allocated_rooms: int               # Rooms allocated to channel
    occupied_rooms: int                # Rooms booked via channel
    available_rooms: int               # Available on channel
    
    # Performance
    conversion_rate: float             # Channel conversion %
    average_rate: float                # Average booking rate
    revenue_contribution: float        # Total revenue from channel
    
    # Sync Status
    last_sync: str                     # Last sync timestamp
    sync_status: str                   # success, pending, failed
```

---

### 6.2 ChannelType Enumeration

**Purpose**: Distribution channel types

```python
class ChannelType(Enum):
    """Distribution channel enumeration"""
    
    OTA = "ota"                   # Online Travel Agency
    GDS = "gds"                   # Global Distribution System
    DIRECT = "direct"             # Direct hotel booking
    CORPORATE = "corporate"       # Corporate booking tool
    WALK_IN = "walk_in"           # Walk-in guests
    VOICE = "voice"               # Phone reservations
```

---

## 7. Common Types & Utilities

### 7.1 DateRange

**Purpose**: Date range representation

```python
@dataclass
class DateRange:
    """Date range with utilities"""
    
    start_date: str                    # YYYY-MM-DD
    end_date: str                      # YYYY-MM-DD
    
    def get_nights(self) -> int:
        """Calculate number of nights"""
        pass
    
    def get_dates(self) -> List[str]:
        """Get list of all dates in range"""
        pass
    
    def overlaps(self, other: 'DateRange') -> bool:
        """Check if overlaps with another range"""
        pass
```

---

### 7.2 Money

**Purpose**: Currency representation with precision

```python
@dataclass
class Money:
    """Money with currency"""
    
    amount: Decimal                    # Precise decimal amount
    currency: str                      # ISO 4217 currency code
    
    def __add__(self, other: 'Money') -> 'Money':
        """Add money (same currency)"""
        pass
    
    def convert_to(self, target_currency: str) -> 'Money':
        """Convert to another currency"""
        pass
    
    def format(self) -> str:
        """Format with currency symbol"""
        pass
```

---

## 8. Database Schema Mapping

### 8.1 Table Structures

**business_blocks**:
```sql
CREATE TABLE business_blocks (
    id VARCHAR(36) PRIMARY KEY,
    block_name VARCHAR(200) NOT NULL UNIQUE,
    group_name VARCHAR(200) NOT NULL,
    block_type VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    room_type VARCHAR(100) NOT NULL,
    room_count INTEGER NOT NULL,
    checkin_date DATE NOT NULL,
    checkout_date DATE NOT NULL,
    cut_off_date DATE,
    rate_per_room DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_status (status),
    INDEX idx_dates (checkin_date, checkout_date),
    INDEX idx_block_type (block_type)
);
```

**rooming_list**:
```sql
CREATE TABLE rooming_list (
    id VARCHAR(36) PRIMARY KEY,
    block_id VARCHAR(36) NOT NULL,
    guest_name VARCHAR(200) NOT NULL,
    guest_email VARCHAR(255),
    guest_phone VARCHAR(50),
    room_type VARCHAR(100) NOT NULL,
    room_number VARCHAR(20),
    reservation_id VARCHAR(36),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (block_id) REFERENCES business_blocks(id),
    INDEX idx_block_id (block_id),
    INDEX idx_reservation_id (reservation_id)
);
```

**inventory_controls**:
```sql
CREATE TABLE inventory_controls (
    id VARCHAR(36) PRIMARY KEY,
    room_type VARCHAR(100) NOT NULL UNIQUE,
    total_rooms INTEGER NOT NULL,
    overbooking_limit INTEGER DEFAULT 0,
    overbooking_strategy VARCHAR(50),
    minimum_sellable INTEGER DEFAULT 0,
    stop_sell_threshold INTEGER DEFAULT 0,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_room_type (room_type)
);
```

---

*Last Updated: 2026-02-06*
