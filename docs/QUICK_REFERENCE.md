# 🚀 Quick Reference Guide - Multi-Property Integration

## Overview

This guide provides quick reference for the new multi-property (Hotel + Apartment + Extended Stay) integration features.

## 🎯 Property Type Detection

### Detection Logic
```python
# Automatic classification based on keywords and duration
property_type = detect_property_type("I need extended stay for 3 weeks")
# Result: "apartment" (extended_stay=True, duration=21 days)

property_type = detect_property_type("Book hotel room for 2 nights") 
# Result: "hotel" (extended_stay=False, duration=2 days)
```

### Keyword Examples
| Property Type | Keywords | Duration |
|--------------|----------|----------|
| Hotel | "hotel", "room", "reservation", "check-in", "night" | <14 days |
| Apartment | "apartment", "unit", "rent", "lease", "studio" | Any |
| Extended Stay | "extended stay", "monthly", "weeks", "corporate housing" | ≥14 days |

## 💰 Extended Stay Pricing

### Discount Structure
```python
# Automatic tiered pricing based on stay duration
pricing = calculate_extended_stay_price("extended_stay", "2024-01-01", "2024-01-21")
# Result: 15% weekly discount = $1,428 (vs $1,680 standard)

pricing = calculate_extended_stay_price("corporate_suite", "2024-01-01", "2024-02-15") 
# Result: 25% monthly discount = $3,240 (vs $4,320 standard)
```

### Quick Calculations
| Nights | Strategy | Discount | Example Rate ($120/night) |
|--------|----------|-----------|----------------------------|
| 7 | Extended Daily | 10% | $756 |
| 14 | Weekly | 15% | $1,428 |
| 21 | Weekly | 15% | $2,142 |
| 30 | Monthly | 25% | $2,700 |
| 45 | Monthly | 25% | $4,050 |

## 🏢 Apartment Operations

### Common Workflows

#### 1. Apartment Search
```javascript
const response = await client.chat.completions.create({
  model: "hotel-ai",
  messages: [{
    role: "user", 
    content: "Find 2-bedroom apartments under $2000/month downtown"
  }],
  tools: [{"type": "function", "function": {"name": "search_apartments"}}]
});
```

#### 2. Lease Application
```javascript
const response = await client.chat.completions.create({
  model: "hotel-ai",
  messages: [{
    role: "user",
    content: "Apply for unit B205, income $75k, credit score 720"
  }],
  tools: [{"type": "function", "function": {"name": "apply_for_lease"}}]
});
```

#### 3. Maintenance Request
```javascript
const response = await client.chat.completions.create({
  model: "hotel-ai",
  messages: [{
    role: "user",
    content: "Leaky faucet in unit A305, urgent repair needed"
  }],
  tools: [{"type": "function", "function": {"name": "request_maintenance"}}]
});
```

## 🏩 Hybrid Accommodation Search

### Cross-Property Comparison
```javascript
const response = await client.chat.completions.create({
  model: "hotel-ai",
  messages: [{
    role: "user",
    content: "I need accommodation for 5 weeks, compare options"
  }],
  tools: [{"type": "function", "function": {"name": "search_hybrid_accommodations"}}]
});

// Response includes:
{
  "extended_stay_rooms": [
    {"room_type": "corporate_suite", "avg_daily": "$135", "total_cost": "$4,725"}
  ],
  "apartment_units": [
    {"unit_type": "two_bedroom", "monthly_rate": "$2100", "total_cost": "$3,675"}
  ],
  "recommendations": [
    {"type": "apartment", "reasoning": "$1,050 savings for 5+ weeks", "priority": "high"}
  ]
}
```

### Recommendation Logic
- **Duration ≥30 days**: Recommend apartments (better long-term value)
- **Duration 14-29 days**: Recommend extended stay hotels (flexibility)
- **Duration <14 days**: Recommend standard hotels (convenience)
- **Business purpose**: Recommend corporate suites
- **Budget sensitive**: Recommend lower-cost options

## 🔗 Workflow Integration

### API Endpoints
```bash
# Multi-property compatible OpenAI endpoints
POST /v1/chat/completions     # Main endpoint (hotel + apartment + extended stay)
GET  /v1/models                # Available AI models
GET  /v1/tools                 # All available functions (including apartment)
GET  /v1/tools/apartment_search  # Schema for apartment search
GET  /v1/tools/apply_for_lease   # Schema for lease applications
```

### State Management
```python
# Enhanced state with multi-property support
state = {
    "property_type": "apartment",           # Detected property type
    "extended_stay": True,                  # Extended stay flag
    "stay_duration_days": 21,               # Extracted duration
    "requires_leasing": True,                 # Apartment-specific needs
    "pricing_strategy": "weekly",             # Auto-selected strategy
    "conversion_options": [...],                # Cross-property upgrades
    "projected_revenue": 3675.00            # Revenue forecasts
}
```

## 🛠️ Development Commands

### Testing Multi-Property Features
```bash
# Test property type detection
pytest tests/test_property_detection.py -v

# Test extended stay pricing
pytest tests/test_pricing_extended_stay.py -v

# Test apartment workflows
pytest tests/test_apartment_workflows.py -v

# Test hybrid search
pytest tests/test_hybrid_search.py -v

# Run all multi-property tests
pytest tests/multi_property/ -v
```

### Debugging
```bash
# Check routing behavior
docker-compose logs ai-app | grep "route_by_property_type"

# Monitor property detection accuracy
curl -X POST 'http://localhost:8000/v1/chat/completions' \
  -d '{"messages": [{"role": "user", "content": "test request"}]}'

# View apartment workflow status
docker-compose exec ai-app python -c "
from agents.neo4j_agent_manager import neo4j_agent_manager
agents = await neo4j_agent_manager.get_agents_by_group('leasing_agents')
print(agents)
"
```

## 📊 Analytics & Monitoring

### Multi-Property KPIs
```python
# Cross-property performance metrics
kpi_data = {
    "hotel_metrics": {
        "occupancy_rate": 78.5,        # Hotel room occupancy %
        "adr": 145.50,                 # Average daily rate
        "revpar": 114.22               # Revenue per available room
    },
    "apartment_metrics": {
        "occupancy_rate": 92.3,        # Apartment unit occupancy %
        "avg_monthly_rent": 1850.00,   # Average monthly rent
        "lease_renewal_rate": 85.7     # Annual renewal rate
    },
    "extended_stay_metrics": {
        "extended_stay_revenue": 45680,  # Extended stay accommodation revenue
        "conversion_rate": 23.4,         # Hotel to extended stay conversion %
        "avg_stay_duration": 28.5        # Average extended stay length
    },
    "cross_property_metrics": {
        "portfolio_revenue": 125750,     # Total revenue across all types
        "conversion_opportunities": 18,     # Potential upgrade opportunities
        "satisfaction_score": 91.2        # Overall satisfaction
    }
}
```

### Real-Time Monitoring
```bash
# Monitor multi-property operations
./docker-dev.sh monitor

# Check apartment application processing
curl -X GET 'http://localhost:8000/v1/analytics/apartments'

# View extended stay conversion rates
curl -X GET 'http://localhost:8000/v1/analytics/extended_stay'
```

## 🚨 Common Issues & Solutions

### Property Type Detection
```python
# Issue: Incorrect property type routing
# Solution: Check keyword scoring and duration extraction
# Debug: Add logging to detect_property_type function
```

### Extended Stay Pricing
```python
# Issue: Discounts not applying correctly
# Solution: Verify stay duration ≥14 days for extended stay rates
# Debug: Check pricing strategy selection logic
```

### Apartment Workflows
```python
# Issue: Apartment nodes not executing
# Solution: Verify workflow graph integration and routing
# Debug: Check conditional edges in graph.py
```

## 📞 Support & Documentation

### Resources
- **📖 Complete Guide**: `docs/MULTI_PROPERTY_INTEGRATION.md`
- **🧪 Testing Suite**: `tests/multi_property/`
- **📊 Analytics Dashboard**: Built-in multi-property KPI tracking
- **🔧 Configuration**: Environment-based feature toggles

### Quick Help Commands
```bash
# Check system health
./docker-dev.sh health

# View multi-property logs
./docker-dev.sh logs | grep -E "(apartment|extended_stay|property_type)"

# Reset multi-property data
./docker-dev.sh db-reset && ./docker-dev.sh start
```

---

**🎉 Your multi-property AI system is ready for hotel + apartment + extended stay operations!**

For detailed implementation guides, architecture, and advanced usage, see the full documentation in the `docs/` directory.