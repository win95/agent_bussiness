# 🏢 Multi-Property Integration Guide

## Overview

The Hotel AI system now supports **seamless multi-property operations**, integrating traditional hotel management with comprehensive apartment and extended stay capabilities. This document provides detailed guidance on using and extending these features.

## 🎯 Multi-Property Architecture

### Property Type Detection
The system automatically detects and routes requests based on:

```python
# Property Type Classification
PROPERTY_TYPES = {
    "hotel": {
        "keywords": ["hotel", "room", "reservation", "booking", "guest", "check-in"],
        "duration": "< 14 days",
        "pricing": "daily/nightly",
        "services": ["housekeeping", "room_service", "concierge"]
    },
    "apartment": {
        "keywords": ["apartment", "unit", "rent", "lease", "tenant", "studio", "bedroom"],
        "duration": "≥ 14 days", 
        "pricing": "monthly/annual",
        "services": ["maintenance", "lease_management", "tenant_services"]
    },
    "extended_stay": {
        "keywords": ["extended stay", "monthly", "long term", "corporate housing", "relocation"],
        "duration": "≥ 14 days",
        "pricing": "hybrid (daily/weekly/monthly discounts)",
        "services": ["hotel_services + apartment_features"]
    }
}
```

### Workflow Integration

```mermaid
graph TD
    A[User Request] --> B{Property Type Detection}
    B -->|Hotel Keywords| C[Hotel Workflow]
    B -->|Apartment Keywords| D[Apartment Workflow]
    B -->|Extended Stay Keywords| E[Extended Stay Workflow]
    
    C --> F[Room Operations]
    C --> G[Guest Services]
    
    D --> H[Lease Management]
    D --> I[Tenant Services]
    
    E --> J[Hybrid Pricing]
    E --> K[Extended Stay Rooms]
    
    F --> L[Standard Daily Rates]
    J --> M[Tiered Discounts]
    J --> N[Cost Comparison]
```

## 💰 Extended Stay Pricing Structure

### Tiered Discount System

| Stay Duration | Strategy | Discount Rate | Example Savings |
|---------------|------------|----------------|----------------|
| 1-6 nights | Standard Daily | 0% | $0 |
| 7-13 nights | Extended Daily | 10% | $70 on $700 stay |
| 14-29 nights | Weekly Rate | 15% | $252 on $1680 stay |
| 30-59 nights | Monthly Rate | 25% | $1170 on $4680 stay |
| 60+ nights | Monthly Rate | 25% | $2700 on $10800 stay |

### Implementation Details

```python
# Pricing Calculation Logic
def calculate_extended_stay_price(base_rate, nights):
    if nights >= 30:
        # Monthly pricing with 25% discount
        months = nights // 30
        remaining_days = nights % 30
        monthly_rate = base_rate * 30 * 0.75
        daily_discount_rate = base_rate * 0.85  # 15% on partial days
        total = months * monthly_rate + remaining_days * daily_discount_rate
        
    elif nights >= 14:
        # Weekly pricing with 15% discount  
        weeks = nights // 7
        remaining_days = nights % 7
        weekly_rate = base_rate * 7 * 0.85
        daily_discount_rate = base_rate * 0.90  # 10% on partial days
        total = weeks * weekly_rate + remaining_days * daily_discount_rate
        
    else:
        # Standard daily with 10% extended stay discount
        total = nights * base_rate * 0.90
    
    return total
```

## 🏢 Apartment Operations

### Lease Management Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant AI as Hotel AI
    participant DB as Neo4j
    participant PM as Property Manager
    
    U->>AI: "Apply for apartment lease"
    AI->>DB: Check unit availability
    AI->>DB: Run tenant screening
    AI->>PM: Assign leasing agent
    AI->>U: Application approved/rejected
    alt Approved
        AI->>DB: Create lease record
        AI->>U: Lease agreement generated
    else Rejected
        AI->>U: Reason and improvement suggestions
    end
```

### Tenant Screening Process

```python
# Screening Criteria
SCREENING_FACTORS = {
    "credit_score": {"weight": 0.30, "minimum": 650},
    "income_ratio": {"weight": 0.25, "maximum": 0.30},  # Rent/Income ≤ 30%
    "employment_history": {"weight": 0.20, "minimum": 6},  # months
    "rental_history": {"weight": 0.15, "minimum": 12},  # months
    "background_check": {"weight": 0.10, "required": True}
}

def calculate_screening_score(applicant_data):
    total_score = 0
    for factor, config in SCREENING_FACTORS.items():
        score = evaluate_factor(applicant_data[factor], config)
        total_score += score * config["weight"]
    return min(total_score, 100)  # Cap at 100
```

## 🔧 Hybrid Accommodation Search

### Comparison Algorithm

```python
async def compare_accommodations(hotel_rooms, apartments, duration):
    # Cost comparison
    hotel_monthly_equivalent = calculate_hotel_monthly(hotel_rooms, duration)
    apartment_monthly = calculate_apartment_monthly(apartments)
    
    # Feature comparison matrix
    features = {
        "hotel": ["daily_housekeeping", "room_service", "concierge", "maintenance"],
        "apartment": ["full_kitchen", "more_space", "privacy", "laundry"]
    }
    
    # Recommendation logic
    if duration >= 30 and apartment_monthly < hotel_monthly_equivalent:
        return recommend_apartment(apartments, "cost_savings")
    elif duration >= 14 and duration < 30:
        return recommend_extended_stay(hotel_rooms, "flexibility")
    else:
        return recommend_hotel(hotel_rooms, "convenience")
```

### Use Case Examples

#### 1. Business Relocation (3 months)
```javascript
const response = await client.chat.completions.create({
  model: "hotel-ai",
  messages: [{
    role: "user", 
    content: "I need corporate housing for 3 months in downtown area, 2-bedroom preferred"
  }],
  tools: [{"type": "function", "function": {"name": "search_hybrid_accommodations"}}]
});

// Response includes:
// - Corporate suite hotel options (15% discount)
// - 2-bedroom apartment listings  
// - Cost comparison: $400/month savings with apartments
// - Recommendation: Apartment for long-term value
```

#### 2. Extended Project Stay (5 weeks)
```javascript
const response = await client.chat.completions.create({
  model: "hotel-ai",
  messages: [{
    role: "user",
    content: "I need accommodation for 5 weeks near office project site"
  }],
  tools: [{"type": "function", "function": {"name": "search_hybrid_accommodations"}}]
});

// Response includes:
// - Extended stay hotel rooms (weekly rates, 15% discount)
// - Monthly apartment options with flexibility
// - Total cost: $2,677 vs $3,150 standard (15% savings)
// - Recommendation: Extended stay hotel for flexibility
```

## 🔗 Cross-Property Conversions

### Hotel to Apartment Upgrade

```python
async def process_hotel_to_apartment_upgrade(guest_id, hotel_stay_days):
    if hotel_stay_days >= 14:  # Eligibility criteria
        # Find similar apartment units
        upgrade_options = await find_upgrade_apartments(
            guest_preferences=guest.preferences,
            hotel_room_type=guest.current_room_type,
            budget_multiplier=1.2  # 20% budget flexibility
        )
        
        # Generate upgrade offer
        upgrade_offer = {
            "current_hotel_cost": calculate_remaining_hotel_cost(guest_id),
            "apartment_monthly_cost": upgrade_options[0]["monthly_rate"],
            "savings_opportunity": calculate_monthly_savings(upgrade_options),
            "lease_terms": ["6_month", "12_month", "month_to_month"],
            "incentives": ["first_month_discount", "waived_application_fee"]
        }
        
        await send_upgrade_offer(guest_id, upgrade_offer)
```

## 📊 Multi-Property Analytics

### KPI Tracking

```python
# Multi-Property Metrics
PROPERTY_KPIS = {
    "hotel": {
        "occupancy_rate": "Hotel room occupancy %",
        "adr": "Average Daily Rate", 
        "revpar": "Revenue Per Available Room",
        "length_of_stay": "Average guest stay duration"
    },
    "apartment": {
        "occupancy_rate": "Unit occupancy %",
        "monthly_rent_average": "Average monthly rent",
        "lease_renewal_rate": "Annual lease renewal %",
        "tenant_retention": "Tenant retention rate",
        "vacancy_duration": "Average vacancy days"
    },
    "extended_stay": {
        "extended_stay_revenue": "Extended stay accommodation revenue",
        "conversion_rate": "Hotel to extended stay conversion %",
        "average_stay_duration": "Average extended stay length",
        "corporate_contracts": "Active corporate housing contracts"
    },
    "cross_property": {
        "portfolio_revenue": "Total revenue across all property types",
        "portfolio_occupancy": "Combined occupancy rate",
        "conversion_opportunities": "Cross-property upgrade potential",
        "guest_lifecycle_value": "Total guest value across all stays"
    }
}
```

## 🛠️ API Integration Examples

### Apartment Operations

```bash
# Search available apartments
curl -X POST 'http://localhost:8000/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "hotel-ai",
    "messages": [{"role": "user", "content": "Find 2-bedroom apartments under $2000/month"}],
    "tools": [{"type": "function", "function": {"name": "search_apartments"}}]
  }'

# Submit lease application  
curl -X POST 'http://localhost:8000/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "hotel-ai",
    "messages": [{"role": "user", "content": "Apply for unit A205, annual income $75k"}],
    "tools": [{"type": "function", "function": {"name": "apply_for_lease"}}]
  }'
```

### Extended Stay Operations

```bash
# Calculate extended stay pricing
curl -X POST 'http://localhost:8000/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "hotel-ai", 
    "messages": [{"role": "user", "content": "Price extended stay for 21 days, deluxe room"}],
    "tools": [{"type": "function", "function": {"name": "calculate_extended_stay_price"}}]
  }'

# Hybrid accommodation comparison
curl -X POST 'http://localhost:8000/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "hotel-ai",
    "messages": [{"role": "user", "content": "Compare options for 6-week stay"}],
    "tools": [{"type": "function", "function": {"name": "search_hybrid_accommodations"}}]
  }'
```

## 🚀 Deployment Considerations

### Database Schema Updates

The multi-property integration requires Neo4j schema updates:

```cypher
// Extended Stay Room Configuration
CREATE (r:ExtendedStayRoom {
  room_type: string,           // 'extended_stay', 'corporate_suite', etc.
  supports_extended_stay: boolean,
  minimum_nights: integer,
  extended_stay_config: {
    includes_housekeeping: boolean,
    kitchen_access: boolean,
    utilities_included: boolean
  }
})

// Apartment Property Types
CREATE (p:Property {
  property_type: 'apartment' | 'hotel' | 'mixed',
  total_units: integer,
  management_company: string,
  amenities: [string]
})

// Lease Management
CREATE (l:Lease {
  lease_start: datetime,
  lease_end: datetime,
  monthly_rent: float,
  security_deposit: float,
  status: 'active' | 'expired' | 'pending_renewal'
})

// Cross-Property Relationships
CREATE (g:Guest)-[:UPGRADE_TO]->(a:Apartment)
CREATE (r:Room)-[:EXTENDED_STAY_OPTION]->(u:Unit)
```

### Environment Configuration

```bash
# Multi-Property Environment Variables
MULTI_PROPERTY_ENABLED=true
EXTENDED_STAY_MIN_NIGHTS=14
APARTMENT_APPLICATION_REQUIRED=true
HYBRID_SEARCH_ENABLED=true
CROSS_PROPERTY_CONVERSION_ENABLED=true

# Extended Stay Pricing
EXTENDED_STAY_WEEKLY_DISCOUNT=0.15
EXTENDED_STAY_MONTHLY_DISCOUNT=0.25
CORPORATE_HOUSING_WEEKLY_DISCOUNT=0.20
CORPORATE_HOUSING_MONTHLY_DISCOUNT=0.30
```

## 🎯 Success Metrics

### Implementation KPIs
- **Property Type Detection Accuracy**: >95% correct routing
- **Extended Stay Conversion Rate**: 20% of eligible guests upgrade
- **Cross-Property Revenue Growth**: 15% increase in portfolio revenue
- **Apartment Lease Processing Time**: <24 hours from application to decision
- **Customer Satisfaction**: >90% satisfaction across all property types

### Business Impact
- **Revenue Diversification**: Stable monthly lease income + hotel flexibility
- **Market Expansion**: Capture extended stay and corporate housing markets  
- **Operational Efficiency**: Single platform for multi-property management
- **Competitive Advantage**: Hybrid accommodation offering in market

---

## 📞 Support & Resources

- **📖 Complete API Documentation**: `/docs` directory
- **🧪 Testing Suite**: `/tests/multi_property/`
- **📊 Analytics Dashboard**: Built-in multi-property KPI tracking
- **🔧 Configuration**: Environment-based feature toggles
- **📝 Migration Scripts**: `/scripts/migration/` for existing properties

For technical support or questions about multi-property integration, please refer to the main README or create an issue in the repository.